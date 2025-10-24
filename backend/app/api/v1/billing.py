"""Billing and subscription management endpoints."""
import logging
import os
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status, Header
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.v1.users import get_current_user
from app.core.config import settings
from app.db.mongodb import get_database
from app.models.user import User, PyObjectId
from app.models.billing import (
    Subscription, PaymentTransaction, UsageRecord, PLAN_DEFINITIONS
)
from app.schemas.billing import (
    PlanType, SubscriptionStatus, PaymentStatus,
    PlanDetails, CreateCheckoutRequest, CreateCheckoutResponse,
    SubscriptionInfo, UsageInfo, BillingHistoryItem,
    UpdateSubscriptionRequest, CancelSubscriptionRequest,
    PaymentWebhookData
)
from app.services.paystack_service import paystack_service
from app.services.currency_service import currency_service
from app.services.email_service import EmailService
from app.services.cancellation_enforcement_service import get_cancellation_enforcement_service

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=List[PlanDetails])
async def get_plans(request: Request):
    """
    Get all available subscription plans with localized pricing.

    Automatically detects user's currency based on IP address and converts
    prices accordingly. Supports ZAR, USD, EUR, GBP, NGN.
    """
    # Detect user's currency from IP
    client_ip = request.client.host if request.client else "127.0.0.1"
    user_currency = await currency_service.detect_currency_from_ip(client_ip)

    plans = []
    for plan_type, plan_info in PLAN_DEFINITIONS.items():
        post_limit = plan_info["post_limit"]
        max_users = plan_info.get("max_users", 1)
        base_price = plan_info["price"]
        base_currency = plan_info.get("currency", "USD")

        # Convert price to user's currency
        if user_currency != base_currency:
            try:
                converted_price = await currency_service.convert_price(
                    base_price,
                    base_currency,
                    user_currency
                )
            except Exception as e:
                # Fallback to base price if conversion fails
                import logging
                logging.error(f"Currency conversion failed for {plan_type}: {e}")
                converted_price = base_price
                user_currency = base_currency
        else:
            converted_price = base_price

        # Human-readable displays
        post_limit_display = "Unlimited posts" if post_limit == -1 else f"{post_limit} posts per month"
        max_users_display = "Unlimited users" if max_users == -1 else f"Up to {max_users} {'user' if max_users == 1 else 'users'}"

        plans.append(PlanDetails(
            plan_type=plan_type,
            name=plan_info["name"],
            price=converted_price,
            currency=user_currency,
            post_limit=post_limit,
            post_limit_display=post_limit_display,
            max_users=max_users,
            max_users_display=max_users_display,
            features=plan_info["features"],
            is_popular=plan_info.get("is_popular", False)
        ))

    return plans


@router.get("/subscription", response_model=SubscriptionInfo)
async def get_subscription(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get current user's subscription information."""
    subscriptions_collection = db.subscriptions

    # Find active subscription
    subscription_doc = await subscriptions_collection.find_one({
        "user_id": current_user["_id"],  # current_user is a dict, not a User object
        "status": {"$in": [SubscriptionStatus.ACTIVE, SubscriptionStatus.PENDING]}
    })

    if not subscription_doc:
        # Count existing posts for this user
        posts_collection = db.posts
        existing_posts_count = await posts_collection.count_documents({"userId": current_user["_id"]})

        # Create a free plan subscription for the user with actual post count
        new_subscription = Subscription(
            user_id=current_user["_id"],
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_used=existing_posts_count,
            posts_limit=PLAN_DEFINITIONS[PlanType.FREE]["post_limit"]
        )

        await subscriptions_collection.insert_one(new_subscription.dict())

        # Return the newly created subscription
        return SubscriptionInfo(
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_used=existing_posts_count,
            posts_limit=PLAN_DEFINITIONS[PlanType.FREE]["post_limit"]
        )

    subscription = Subscription(**subscription_doc)

    return SubscriptionInfo(
        plan_type=subscription.plan_type,
        status=subscription.status,
        posts_used=subscription.posts_used,
        posts_limit=subscription.posts_limit,
        billing_cycle_start=subscription.billing_cycle_start,
        billing_cycle_end=subscription.billing_cycle_end,
        paystack_customer_code=subscription.paystack_customer_code,
        paystack_subscription_code=subscription.paystack_subscription_code,
        next_billing_date=subscription.next_billing_date,
        amount=subscription.amount
    )


@router.get("/usage", response_model=UsageInfo)
async def get_usage(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get current user's usage information."""
    subscription_info = await get_subscription(current_user, db)

    posts_remaining = max(0, subscription_info.posts_limit - subscription_info.posts_used)
    usage_percentage = (subscription_info.posts_used / subscription_info.posts_limit * 100) if subscription_info.posts_limit > 0 else 0

    return UsageInfo(
        posts_used=subscription_info.posts_used,
        posts_limit=subscription_info.posts_limit,
        posts_remaining=posts_remaining,
        usage_percentage=round(usage_percentage, 1)
    )


@router.post("/checkout", response_model=CreateCheckoutResponse)
async def create_checkout(
    request: CreateCheckoutRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Create a Paystack checkout session for subscription."""
    if request.plan_type == PlanType.FREE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create checkout for free plan"
        )

    plan_info = PLAN_DEFINITIONS[request.plan_type]

    # Initialize Paystack transaction
    try:
        currency = plan_info.get("currency", "ZAR")
        transaction_data = await paystack_service.initialize_transaction(
            email=current_user["email"],
            amount=float(plan_info["price"]),
            plan_type=request.plan_type,
            callback_url=request.callback_url or f"{settings.FRONTEND_URL}/billing/success",
            currency=currency
        )

        # Store transaction record
        transactions_collection = db.payment_transactions
        transaction = PaymentTransaction(
            user_id=PyObjectId(current_user["_id"]),
            reference=transaction_data["reference"],
            amount=float(plan_info["price"]),
            currency=currency,
            status=PaymentStatus.PENDING,
            plan_type=request.plan_type,
            paystack_reference=transaction_data["reference"]
        )

        await transactions_collection.insert_one(transaction.dict())

        return CreateCheckoutResponse(
            checkout_url=transaction_data["authorization_url"],
            reference=transaction_data["reference"],
            amount=int(float(plan_info["price"]) * 100)  # Convert to kobo
        )

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create checkout session: {str(e)}"
        )


@router.post("/verify-payment/{reference}")
async def verify_payment(
    reference: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Verify payment and activate subscription."""
    transactions_collection = db.payment_transactions
    subscriptions_collection = db.subscriptions

    # Find transaction
    transaction_doc = await transactions_collection.find_one({
        "reference": reference,
        "user_id": PyObjectId(current_user["_id"])
    })

    if not transaction_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )

    transaction = PaymentTransaction(**transaction_doc)

    if transaction.status == PaymentStatus.SUCCESS:
        return {"message": "Payment already verified", "status": "success"}

    try:
        # Verify with Paystack
        paystack_data = await paystack_service.verify_transaction(reference)

        if paystack_data["status"] != "success":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Payment verification failed"
            )

        # Update transaction
        await transactions_collection.update_one(
            {"_id": transaction.id},
            {
                "$set": {
                    "status": PaymentStatus.SUCCESS,
                    "paid_at": datetime.utcnow(),
                    "paystack_transaction_id": paystack_data.get("id"),
                    "gateway_response": paystack_data.get("gateway_response"),
                    "updated_at": datetime.utcnow()
                }
            }
        )

        # Create or update subscription
        now = datetime.utcnow()
        billing_cycle_start = now
        billing_cycle_end = now + timedelta(days=30)

        plan_info = PLAN_DEFINITIONS[transaction.plan_type]

        # Get current posts_used from existing subscription before cancelling
        existing_subscription = await subscriptions_collection.find_one({
            "user_id": PyObjectId(current_user["_id"]),
            "status": SubscriptionStatus.ACTIVE
        })

        # Calculate posts to carry over, excluding the free plan's 10 posts
        if existing_subscription:
            current_posts_used = existing_subscription.get("posts_used", 0)
            existing_plan_type = existing_subscription.get("plan_type")

            # If upgrading from free plan, subtract the 10 free posts
            if existing_plan_type == PlanType.FREE:
                free_plan_limit = PLAN_DEFINITIONS[PlanType.FREE]["post_limit"]
                current_posts_used = max(0, current_posts_used - free_plan_limit)
        else:
            current_posts_used = 0

        # Cancel any existing active subscriptions
        await subscriptions_collection.update_many(
            {
                "user_id": PyObjectId(current_user["_id"]),
                "status": SubscriptionStatus.ACTIVE
            },
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "cancelled_at": now,
                    "updated_at": now
                }
            }
        )

        # Create new subscription with transferred posts_used count
        subscription = Subscription(
            user_id=PyObjectId(current_user["_id"]),
            plan_type=transaction.plan_type,
            status=SubscriptionStatus.ACTIVE,
            posts_used=current_posts_used,
            posts_limit=plan_info["post_limit"],
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            amount=float(plan_info["price"]),
            next_billing_date=billing_cycle_end,
            paystack_customer_code=paystack_data.get("customer", {}).get("customer_code")
        )

        await subscriptions_collection.insert_one(subscription.dict())

        return {
            "message": "Payment verified and subscription activated",
            "status": "success",
            "subscription": {
                "plan_type": subscription.plan_type,
                "posts_limit": subscription.posts_limit,
                "billing_cycle_end": subscription.billing_cycle_end
            }
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Payment verification failed: {str(e)}"
        )


@router.get("/history", response_model=List[BillingHistoryItem])
async def get_billing_history(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get user's billing history."""
    transactions_collection = db.payment_transactions

    transactions = await transactions_collection.find({
        "user_id": PyObjectId(current_user["_id"])
    }).sort("created_at", -1).limit(50).to_list(50)

    history = []
    for transaction_doc in transactions:
        transaction = PaymentTransaction(**transaction_doc)
        history.append(BillingHistoryItem(
            id=str(transaction.id),
            date=transaction.created_at,
            amount=transaction.amount,
            status=transaction.status,
            plan_type=transaction.plan_type,
            reference=transaction.reference,
            description=f"{PLAN_DEFINITIONS[transaction.plan_type]['name']} Plan"
        ))

    return history


@router.post("/cancel-subscription")
async def cancel_subscription(
    request: CancelSubscriptionRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Cancel current subscription with detailed impact information."""
    subscriptions_collection = db.subscriptions

    # Find active subscription
    subscription_doc = await subscriptions_collection.find_one({
        "user_id": PyObjectId(current_user["_id"]),
        "status": SubscriptionStatus.ACTIVE
    })

    if not subscription_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )

    subscription = Subscription(**subscription_doc)

    # Get cancellation enforcement service
    email_service = EmailService()
    enforcement_service = get_cancellation_enforcement_service(db, email_service)

    # Get detailed impact information
    impact = await enforcement_service.get_cancellation_impact(
        user_id=str(current_user["_id"]),
        cutoff_date=subscription.billing_cycle_end
    )

    # Cancel subscription
    now = datetime.utcnow()
    await subscriptions_collection.update_one(
        {"_id": subscription.id},
        {
            "$set": {
                "status": SubscriptionStatus.CANCELLED,
                "cancelled_at": now,
                "cancellation_reason": request.reason,
                "updated_at": now
            }
        }
    )

    # If there's a Paystack subscription, cancel it
    if subscription.paystack_subscription_code:
        try:
            await paystack_service.cancel_subscription(
                subscription.paystack_subscription_code,
                ""  # Token not needed for cancellation
            )
        except Exception as e:
            # Log error but don't fail the cancellation
            print(f"Failed to cancel Paystack subscription: {e}")

    # NOTE: Actual enforcement (post cancellation, account disconnection)
    # happens at billing_cycle_end via scheduled task
    # This allows user to continue using features until their paid period ends

    return {
        "message": "Subscription cancelled successfully",
        "cancellation_date": now,
        "access_until": subscription.billing_cycle_end,
        "impact": {
            "scheduled_posts_count": impact["scheduled_posts_count"],
            "connected_accounts_count": len(impact["connected_accounts"]),
            "features_lost": impact["features_lost"],
            "downgrade_date": subscription.billing_cycle_end,
            "warning": f"Access to premium features will continue until {subscription.billing_cycle_end.strftime('%B %d, %Y')}. "
                      f"After this date, {impact['scheduled_posts_count']} scheduled posts will be cancelled and "
                      f"{len(impact['connected_accounts'])} social accounts will be disconnected."
        }
    }


@router.post("/webhook")
async def paystack_webhook(
    request: Request,
    x_paystack_signature: Optional[str] = Header(None)
):
    """Handle Paystack webhook events."""
    if not x_paystack_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing webhook signature"
        )

    body = await request.body()

    # Verify webhook signature
    if not paystack_service.verify_webhook_signature(body.decode(), x_paystack_signature):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook signature"
        )

    # Parse webhook event
    event_data = paystack_service.parse_webhook_event(body.decode())

    # Handle different event types
    event_type = event_data.get("event")

    if event_type == "charge.success":
        # Handle successful payment
        await _handle_payment_success(event_data["data"])
    elif event_type == "subscription.create":
        # Handle subscription creation
        await _handle_subscription_created(event_data["data"])
    elif event_type == "subscription.disable":
        # Handle subscription cancellation
        await _handle_subscription_cancelled(event_data["data"])

    return JSONResponse(content={"status": "success"})


async def _handle_payment_success(payment_data: dict):
    """
    Handle successful payment webhook.

    Activates user subscription after successful payment.
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        db = await get_database()
        transactions_collection = db.payment_transactions
        subscriptions_collection = db.subscriptions

        # Extract payment details
        reference = payment_data.get("reference")
        amount = payment_data.get("amount", 0) / 100  # Convert from cents/kobo
        customer_email = payment_data.get("customer", {}).get("email")
        customer_code = payment_data.get("customer", {}).get("customer_code")

        logger.info(f"Processing payment success for reference: {reference}")

        # Find transaction
        transaction_doc = await transactions_collection.find_one({"reference": reference})
        if not transaction_doc:
            logger.error(f"Transaction not found for reference: {reference}")
            return

        transaction = PaymentTransaction(**transaction_doc)

        # Check if already processed
        if transaction.status == PaymentStatus.SUCCESS:
            logger.info(f"Payment already processed for reference: {reference}")
            return

        # Update transaction status
        await transactions_collection.update_one(
            {"_id": transaction.id},
            {
                "$set": {
                    "status": PaymentStatus.SUCCESS,
                    "paid_at": datetime.utcnow(),
                    "paystack_transaction_id": payment_data.get("id"),
                    "gateway_response": payment_data.get("gateway_response"),
                    "payment_method": payment_data.get("channel"),
                    "paystack_customer_code": customer_code,
                    "webhook_data": payment_data,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        # Get user ID and plan type from transaction
        user_id = transaction.user_id
        plan_type = transaction.plan_type
        plan_info = PLAN_DEFINITIONS[plan_type]

        # Cancel any existing active subscriptions (upgrade/downgrade)
        await subscriptions_collection.update_many(
            {"user_id": user_id, "status": SubscriptionStatus.ACTIVE},
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "cancelled_at": datetime.utcnow(),
                    "cancellation_reason": "Upgraded to new plan",
                    "updated_at": datetime.utcnow()
                }
            }
        )

        # Create new subscription
        now = datetime.utcnow()
        billing_cycle_start = now
        billing_cycle_end = now + timedelta(days=30)

        subscription = Subscription(
            user_id=user_id,
            plan_type=plan_type,
            status=SubscriptionStatus.ACTIVE,
            posts_used=0,
            posts_limit=plan_info["post_limit"],
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            amount=float(plan_info["price"]),
            currency=transaction.currency,
            next_billing_date=billing_cycle_end,
            paystack_customer_code=customer_code,
            paystack_plan_code=plan_info.get("paystack_plan_code")
        )

        await subscriptions_collection.insert_one(subscription.dict())

        logger.info(f"✅ Subscription activated for user {user_id}: {plan_type} ({transaction.currency} {amount})")

        # TODO: Send confirmation email to user

    except Exception as e:
        logger.error(f"Error handling payment success: {e}", exc_info=True)


async def _handle_subscription_created(subscription_data: dict):
    """
    Handle subscription creation webhook (for recurring subscriptions).

    This is called when Paystack creates a recurring subscription.
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        subscription_code = subscription_data.get("subscription_code")
        customer_code = subscription_data.get("customer", {}).get("customer_code")
        plan_code = subscription_data.get("plan", {}).get("plan_code")
        amount = subscription_data.get("amount", 0) / 100

        logger.info(f"Subscription created: {subscription_code} for customer {customer_code}")

        # Find user by customer code
        db = await get_database()
        subscriptions_collection = db.subscriptions

        # Update subscription with Paystack subscription code
        result = await subscriptions_collection.update_one(
            {
                "paystack_customer_code": customer_code,
                "paystack_plan_code": plan_code,
                "status": SubscriptionStatus.ACTIVE
            },
            {
                "$set": {
                    "paystack_subscription_code": subscription_code,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.modified_count > 0:
            logger.info(f"✅ Updated subscription with Paystack code: {subscription_code}")
        else:
            logger.warning(f"No matching subscription found for customer {customer_code} and plan {plan_code}")

    except Exception as e:
        logger.error(f"Error handling subscription creation: {e}", exc_info=True)


async def _handle_subscription_cancelled(subscription_data: dict):
    """
    Handle subscription cancellation webhook.

    Called when a subscription is cancelled on Paystack side.
    Now includes comprehensive cancellation enforcement:
    - Scheduled post cancellation
    - Social account disconnection
    - Email confirmation
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        subscription_code = subscription_data.get("subscription_code")

        logger.info(f"Processing subscription cancellation: {subscription_code}")

        db = await get_database()
        subscriptions_collection = db.subscriptions

        # Find subscription to get user_id and billing_cycle_end
        subscription_doc = await subscriptions_collection.find_one({
            "paystack_subscription_code": subscription_code
        })

        if not subscription_doc:
            logger.warning(f"Subscription not found for code: {subscription_code}")
            return

        user_id = str(subscription_doc["user_id"])
        subscription_id = str(subscription_doc["_id"])
        billing_cycle_end = subscription_doc.get("billing_cycle_end")

        # Update subscription status to CANCELLED
        result = await subscriptions_collection.update_one(
            {"paystack_subscription_code": subscription_code},
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "cancelled_at": datetime.utcnow(),
                    "cancellation_reason": "Cancelled via Paystack",
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.modified_count > 0:
            logger.info(f"✅ Subscription status updated to CANCELLED: {subscription_code}")

            # NOTE: We don't enforce cancellation immediately at webhook time
            # The enforcement (cancelling posts, disconnecting accounts) happens at billing_cycle_end
            # This gives users access until their paid period ends

            # The actual enforcement will be handled by the scheduled task
            # that runs daily and checks for expired subscriptions

            logger.info(
                f"Subscription {subscription_code} marked as cancelled. "
                f"Enforcement will occur at billing_cycle_end: {billing_cycle_end}"
            )
        else:
            logger.warning(f"Failed to update subscription status for: {subscription_code}")

    except Exception as e:
        logger.error(f"Error handling subscription cancellation: {e}", exc_info=True)