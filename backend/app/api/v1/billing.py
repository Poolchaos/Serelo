# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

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

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.rate_limit import limiter, RATE_LIMITS, get_rate_limit
from app.db.mongodb import get_database
from app.models.user import User, PyObjectId
from app.models.billing import (
    Subscription, PaymentTransaction, UsageRecord, PLAN_DEFINITIONS, PLAN_HIERARCHY, get_word_limit_for_plan, get_post_limit_for_plan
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
from app.services.email_service import email_service, EmailService
from app.services.cancellation_enforcement_service import get_cancellation_enforcement_service
from app.services.analytics import analytics_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/exchange-rates")
@limiter.limit(get_rate_limit("api_read"))
async def get_exchange_rates(
    request: Request,
    base_currency: str = "ZAR",
    target_currencies: Optional[str] = None
):
    """
    Get current exchange rates for currency conversion.

    Rates are cached for 1 hour to minimize API calls.
    Base currency is ZAR since all Paystack plans are in ZAR.

    Query Parameters:
        base_currency: Base currency code (default: ZAR)
        target_currencies: Comma-separated list of target currencies (e.g., "USD,EUR,GBP")
                          If not provided, returns all supported currencies

    Returns:
        Dictionary of exchange rates with timestamp

    Example Response:
        {
            "base_currency": "ZAR",
            "rates": {
                "USD": 0.054,
                "EUR": 0.050,
                "GBP": 0.043
            },
            "timestamp": "2025-10-24T10:30:00Z"
        }
    """
    try:
        # Parse target currencies
        targets = ["USD", "EUR", "GBP", "NGN"]  # Default supported currencies
        if target_currencies:
            targets = [c.strip().upper() for c in target_currencies.split(",")]

        # Fetch rates
        rates = {}
        for target in targets:
            if target != base_currency:
                try:
                    rate = await currency_service.get_exchange_rate(base_currency, target)
                    rates[target] = float(rate)
                except Exception as e:
                    logger.warning(f"Failed to get rate for {base_currency} -> {target}: {e}")

        return {
            "base_currency": base_currency,
            "rates": rates,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

    except Exception as e:
        logger.error(f"Error fetching exchange rates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch exchange rates"
        )


@router.get("/plans", response_model=List[PlanDetails])
@limiter.limit(get_rate_limit("api_read"))
async def get_plans(
    request: Request,
    currency: Optional[str] = None
):
    """
    Get all available subscription plans with localized pricing.

    Automatically detects user's currency based on IP address and returns
    appropriate prices. Supports ZAR (South Africa) and USD (default/international).

    Prices are converted in real-time using current exchange rates.
    Base prices are stored in ZAR (Paystack requirement), converted to USD for display.

    Query Parameters:
        currency: Optional currency override (ZAR or USD)
    """
    # Allow manual currency override via query parameter
    if currency and currency.upper() in ["ZAR", "USD", "EUR", "GBP", "NGN"]:
        user_currency = currency.upper()
    else:
        # Detect user's currency from IP
        # In Docker/production, check forwarded headers first
        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or
            request.headers.get("X-Real-IP", "") or
            (request.client.host if request.client else "127.0.0.1")
        )

        logger.info(f"Detecting currency for client IP: {client_ip}")
        user_currency = await currency_service.detect_currency_from_ip(client_ip)

        logger.info(f"Currency detection result for IP {client_ip}: {user_currency}")

        # Default to ZAR for South African users, USD for international
        if user_currency not in ["ZAR", "USD", "EUR", "GBP", "NGN"]:
            user_currency = "USD"

    logger.info(f"Processing plans request with currency: {user_currency}")

    plans = []
    for plan_type, plan_info in PLAN_DEFINITIONS.items():
        word_limit = plan_info["word_limit"]
        max_users = plan_info.get("max_users", 1)

        # Base price is always in ZAR (Paystack requirement)
        base_price_zar = plan_info["price"]

        logger.info(f"Plan {plan_type}: base_price_zar = {base_price_zar}, target_currency = {user_currency}")

        # Handle "Contact Sales" plans (price is None)
        if base_price_zar is None:
            price = None
            logger.info(f"Plan {plan_type}: Contact sales plan, price = None")
        # Convert to user's currency if needed
        elif user_currency == "ZAR":
            price = base_price_zar
            logger.info(f"Plan {plan_type}: using ZAR base price = {price}")
        else:
            # Real-time conversion from ZAR to target currency
            logger.info(f"Plan {plan_type}: attempting conversion from ZAR to {user_currency}")
            price = await currency_service.convert_price(
                base_price_zar,
                "ZAR",
                user_currency
            )
            logger.info(f"Plan {plan_type}: converted price = {price} {user_currency}")

        # Human-readable displays
        if word_limit == -1:
            word_limit_display = "Unlimited words"
        elif plan_type == "free":
            word_limit_display = f"{word_limit:,} words (lifetime)"
        else:
            word_limit_display = f"{word_limit:,} words per month"
        max_users_display = "Unlimited users" if max_users == -1 else f"Up to {max_users} {'user' if max_users == 1 else 'users'}"

        plans.append(PlanDetails(
            plan_type=plan_type,
            name=plan_info["name"],
            price=float(price) if isinstance(price, Decimal) and price is not None else price,
            currency=user_currency,
            post_limit=word_limit,  # Using word_limit but keeping field name for compatibility
            post_limit_display=word_limit_display,
            max_users=max_users,
            max_users_display=max_users_display,
            features=plan_info["features"],
            is_popular=plan_info.get("is_popular", False),
            contact_sales=plan_info.get("contact_sales", False)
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
        # Count existing usage for this user
        posts_collection = db.posts
        existing_posts = await posts_collection.find({"userId": current_user["_id"]}).to_list(None)
        existing_words_used = sum(post.get("word_count", 0) for post in existing_posts)
        existing_posts_count = len(existing_posts)

        # Create a free plan subscription for the user with actual usage
        from app.models.billing import get_post_limit_for_plan
        post_limit = get_post_limit_for_plan(PlanType.FREE)

        new_subscription = Subscription(
            user_id=current_user["_id"],
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=existing_posts_count,
            posts_limit=post_limit,
            words_used=existing_words_used,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE].get("word_limit", 0)  # Deprecated
        )

        await subscriptions_collection.insert_one(new_subscription.dict())

        # Return the newly created subscription
        return SubscriptionInfo(
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=existing_posts_count,
            posts_limit=post_limit,
            words_used=existing_words_used,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE].get("word_limit", 0)
        )

    subscription = Subscription(**subscription_doc)

    # Check if subscription should be expired (cancel_at_period_end && past billing_cycle_end)
    now = datetime.utcnow()
    if subscription.cancel_at_period_end and subscription.billing_cycle_end and now > subscription.billing_cycle_end:
        # Update to CANCELLED status
        await subscriptions_collection.update_one(
            {"_id": subscription.id},
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "updated_at": now
                }
            }
        )
        subscription.status = SubscriptionStatus.CANCELLED

    return SubscriptionInfo(
        plan_type=subscription.plan_type,
        status=subscription.status,
        posts_generated=subscription.posts_generated,
        posts_limit=subscription.posts_limit,
        words_used=subscription.words_used,
        words_limit=subscription.words_limit,
        billing_cycle_start=subscription.billing_cycle_start,
        billing_cycle_end=subscription.billing_cycle_end,
        paystack_customer_code=subscription.paystack_customer_code,
        paystack_subscription_code=subscription.paystack_subscription_code,
        next_billing_date=subscription.next_billing_date,
        amount=float(subscription.amount) if subscription.amount else None,
        currency=subscription.currency,
        cancel_at_period_end=subscription.cancel_at_period_end,
        downgrade_to=subscription.downgrade_to
    )


@router.get("/usage", response_model=UsageInfo)
async def get_usage(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get current user's usage information."""
    subscription_info = await get_subscription(current_user, db)

    # Calculate post-based usage (primary)
    if subscription_info.posts_limit == -1:
        posts_remaining = -1  # Unlimited
        usage_percentage = 0.0  # No limit, so no percentage
    else:
        posts_remaining = max(0, subscription_info.posts_limit - subscription_info.posts_generated)
        usage_percentage = (subscription_info.posts_generated / subscription_info.posts_limit * 100) if subscription_info.posts_limit > 0 else 0

    # Calculate word-based usage (deprecated, for backward compatibility)
    if subscription_info.words_limit == -1 or subscription_info.words_limit == 0:
        words_remaining = 0
    else:
        words_remaining = max(0, subscription_info.words_limit - subscription_info.words_used)

    return UsageInfo(
        posts_generated=subscription_info.posts_generated,
        posts_limit=subscription_info.posts_limit,
        posts_remaining=posts_remaining,
        words_used=subscription_info.words_used,
        words_limit=subscription_info.words_limit,
        words_remaining=words_remaining,
        usage_percentage=round(usage_percentage, 1)
    )


@router.post("/checkout", response_model=CreateCheckoutResponse)
async def create_checkout(
    request: CreateCheckoutRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Create a Paystack checkout session for subscription.

    Security measures:
    - Prevents resubscribing during active billing cycle
    - Blocks users with cancel_at_period_end from resubscribing until cycle ends
    - Prevents payment gaming/fraud
    """
    if request.plan_type == PlanType.FREE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create checkout for free plan"
        )

    # Prevent direct checkout for Enterprise plan
    if request.plan_type == PlanType.ENTERPRISE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enterprise plan requires contacting sales. Please email sales@serelo.co.za"
        )

    subscriptions_collection = db.subscriptions

    # Check for existing active subscription
    existing_subscription = await subscriptions_collection.find_one({
        "user_id": PyObjectId(current_user["_id"]),
        "status": SubscriptionStatus.ACTIVE,
        "$or": [
            {"cancel_at_period_end": False},  # Active subscription
            {"cancel_at_period_end": True}    # Subscription marked for cancellation
        ]
    })

    if existing_subscription:
        subscription = Subscription(**existing_subscription)
        requested_plan = request.plan_type

        # Check if this is an upgrade (moving to a higher tier)
        current_tier = PLAN_HIERARCHY.get(subscription.plan_type, 0)
        requested_tier = PLAN_HIERARCHY.get(requested_plan, 0)
        is_upgrade = requested_tier > current_tier        # ALLOW UPGRADES: If user is upgrading, let them proceed
        # The webhook will handle cancelling the old subscription and activating the new one
        if is_upgrade:
            logger.info(f"User {current_user['_id']} upgrading from {subscription.plan_type} to {requested_plan}")
            # Continue with subscription creation - webhook will handle transition

        # HANDLE DOWNGRADES: Schedule for end of billing period, NO immediate payment
        elif requested_tier < current_tier:
            logger.info(f"User {current_user['_id']} downgrading from {subscription.plan_type} to {requested_plan}")

            # Mark current subscription for downgrade at period end
            await subscriptions_collection.update_one(
                {"_id": subscription.id},
                {
                    "$set": {
                        "downgrade_to": requested_plan,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            plan_info = PLAN_DEFINITIONS[requested_plan]

            # Send email notification that downgrade is scheduled
            from app.services.email_service import EmailService
            email_service = EmailService()
            try:
                await email_service.send_downgrade_scheduled_email(
                    to_email=current_user["email"],
                    user_name=current_user.get("name", ""),
                    current_plan=subscription.plan_type,
                    new_plan=requested_plan,
                    effective_date=subscription.billing_cycle_end
                )
                logger.info(f"Sent downgrade scheduled email to {current_user['email']}")
            except Exception as e:
                logger.error(f"Failed to send downgrade scheduled email: {e}")
                # Don't fail the request if email fails

            # Return success WITHOUT creating payment session
            return {
                "message": f"Downgrade to {plan_info['name']} scheduled",
                "status": "success",
                "downgrade_scheduled": True,
                "effective_date": subscription.billing_cycle_end.isoformat() if subscription.billing_cycle_end else None,
                "current_plan": subscription.plan_type,
                "downgrade_to": requested_plan,
                "billing_cycle_end": subscription.billing_cycle_end.isoformat() if subscription.billing_cycle_end else None,
            }

        # BLOCK SAME PLAN resubscription
        elif requested_tier == current_tier:
            if subscription.cancel_at_period_end:
                # User cancelled but still has access - prevent resubscription to same plan
                if subscription.billing_cycle_end and datetime.utcnow() < subscription.billing_cycle_end:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"You already have an active subscription that runs until "
                            f"{subscription.billing_cycle_end.strftime('%B %d, %Y')}. "
                            f"You cannot subscribe to the same plan until your current billing period ends. "
                            f"This prevents duplicate charges."
                        )
                    )
            else:
                # User has fully active subscription to same plan - prevent duplicate
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"You already have an active {subscription.plan_type.upper()} subscription. "
                        f"If you want to upgrade, please choose a higher tier plan. "
                        f"If you want to cancel, use the cancellation option."
                    )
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
            amount=int(float(plan_info["price"]) * 100),  # Convert to kobo
            currency=currency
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
        logger.info(f"Verifying payment for reference: {reference}, user: {current_user.get('email')}")
        paystack_data = await paystack_service.verify_transaction(reference)
        logger.info(f"Paystack verification response: {paystack_data}")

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
                    "paystack_transaction_id": str(paystack_data["id"]) if paystack_data.get("id") is not None else None,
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

        # Get current posts_used from existing subscription
        existing_subscription = await subscriptions_collection.find_one({
            "user_id": PyObjectId(current_user["_id"]),
            "status": SubscriptionStatus.ACTIVE
        })

        # Detect if this is an upgrade or downgrade
        is_downgrade = False
        is_upgrade = False

        if existing_subscription:
            current_plan_type = existing_subscription.get("plan_type")
            new_plan_type = transaction.plan_type

            # Use centralized plan hierarchy
            current_tier = PLAN_HIERARCHY.get(current_plan_type, 0)
            new_tier = PLAN_HIERARCHY.get(new_plan_type, 0)

            if new_tier < current_tier:
                is_downgrade = True
            elif new_tier > current_tier:
                is_upgrade = True

        # Handle DOWNGRADE: Set downgrade_to, keep current subscription active
        if is_downgrade and existing_subscription:
            await subscriptions_collection.update_one(
                {"_id": existing_subscription["_id"]},
                {
                    "$set": {
                        "downgrade_to": transaction.plan_type,
                        "updated_at": now
                    }
                }
            )

            # Return early - don't create new subscription yet
            return {
                "message": f"Downgrade to {plan_info['name']} scheduled for end of current billing period",
                "status": "success",
                "downgrade_scheduled": True,
                "effective_date": existing_subscription.get("billing_cycle_end"),
                "subscription": {
                    "plan_type": existing_subscription.get("plan_type"),
                    "words_limit": existing_subscription.get("words_limit"),
                    "billing_cycle_end": existing_subscription.get("billing_cycle_end"),
                    "downgrade_to": transaction.plan_type
                }
            }

        # Handle UPGRADE or NEW subscription: Immediate activation
        # Calculate words to carry over from existing subscription
        if existing_subscription:
            current_words_used = existing_subscription.get("words_used", 0)
            existing_plan_type = existing_subscription.get("plan_type")

            # If upgrading from free plan, subtract the free plan's word limit
            # This prevents users from carrying over all their free usage
            if existing_plan_type == PlanType.FREE:
                free_word_limit = get_word_limit_for_plan(PlanType.FREE)
                current_words_used = max(0, current_words_used - free_word_limit)
        else:
            current_words_used = 0

        # Cancel any existing active subscriptions (for upgrades)
        await subscriptions_collection.update_many(
            {
                "user_id": PyObjectId(current_user["_id"]),
                "status": SubscriptionStatus.ACTIVE
            },
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "cancelled_at": now,
                    "cancellation_reason": "Upgraded to new plan" if is_upgrade else "New subscription",
                    "updated_at": now
                }
            }
        )

        # Create new subscription with transferred words_used count
        subscription = Subscription(
            user_id=PyObjectId(current_user["_id"]),
            plan_type=transaction.plan_type,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=0,
            posts_limit=get_post_limit_for_plan(transaction.plan_type),
            words_used=current_words_used,
            words_limit=plan_info["word_limit"],
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            amount=float(plan_info["price"]),
            next_billing_date=billing_cycle_end,
            paystack_customer_code=paystack_data.get("customer", {}).get("customer_code")
        )

        await subscriptions_collection.insert_one(subscription.dict())

        # Update user's plan field to match new subscription
        users_collection = db.users
        user_doc = await users_collection.find_one({"_id": PyObjectId(current_user["_id"])})
        old_plan = user_doc.get("plan", "free") if user_doc else "free"

        await users_collection.update_one(
            {"_id": PyObjectId(current_user["_id"])},
            {"$set": {"plan": transaction.plan_type, "updated_at": now}}
        )

        # Track user upgrade event
        analytics_service.track(
            user_id=str(current_user["_id"]),
            event="user_upgraded",
            properties={
                "from_plan": old_plan,
                "to_plan": transaction.plan_type,
                "amount": float(plan_info["price"]),
                "currency": plan_info.get("currency", "ZAR"),
                "payment_method": paystack_data.get("channel", "unknown"),
                "is_upgrade": is_upgrade,
                "billing_cycle_days": 30
            }
        )

        # Send subscription started email for upgrades/new subscriptions
        try:
            from app.services.email_service import EmailService
            email_service = EmailService()
            await email_service.send_subscription_started_email(
                to_email=current_user["email"],
                user_name=current_user.get("name", ""),
                plan_name=subscription.plan_type.title(),
                amount=plan_info["price"],
                currency=plan_info.get("currency", "ZAR")
            )
            logger.info(f"Subscription started email sent to {current_user['email']} for {subscription.plan_type}")
        except Exception as e:
            logger.error(f"Failed to send subscription started email: {e}")
            # Don't fail the request if email fails

        return {
            "message": "Payment verified and subscription activated",
            "status": "success",
            "subscription": {
                "plan_type": subscription.plan_type,
                "words_limit": subscription.words_limit,
                "billing_cycle_end": subscription.billing_cycle_end
            }
        }

    except Exception as e:
        logger.error(f"Payment verification failed for reference {reference}: {str(e)}", exc_info=True)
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
    """
    Cancel current subscription with grace period until billing cycle ends.

    The subscription will remain ACTIVE until the current billing period ends,
    allowing users to continue using premium features they've already paid for.
    Auto-renewal will be disabled on Paystack.
    """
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

    # Check if already marked for cancellation
    if subscription.cancel_at_period_end:
        return {
            "message": "Subscription already scheduled for cancellation",
            "cancellation_date": subscription.cancelled_at,
            "access_until": subscription.billing_cycle_end,
            "status": "already_cancelled"
        }

    # Get cancellation enforcement service
    email_service = EmailService()
    enforcement_service = get_cancellation_enforcement_service(db, email_service)

    # Get detailed impact information
    impact = await enforcement_service.get_cancellation_impact(
        user_id=str(current_user["_id"]),
        cutoff_date=subscription.billing_cycle_end
    )

    # Mark subscription for cancellation at period end (don't cancel immediately)
    now = datetime.utcnow()
    await subscriptions_collection.update_one(
        {"_id": subscription.id},
        {
            "$set": {
                "cancel_at_period_end": True,  # Mark for cancellation
                "status": SubscriptionStatus.ACTIVE,  # Keep ACTIVE until period ends
                "cancelled_at": now,
                "cancellation_reason": request.reason,
                "updated_at": now
            }
        }
    )

    # Disable auto-renewal on Paystack (but don't cancel the subscription)
    if subscription.paystack_subscription_code:
        try:
            # Paystack's disable endpoint stops future charges but keeps current period active
            await paystack_service.cancel_subscription(
                subscription.paystack_subscription_code,
                ""  # Token parameter (not used by Paystack disable endpoint)
            )
            logger.info(f"Disabled auto-renewal for Paystack subscription: {subscription.paystack_subscription_code}")
        except Exception as e:
            # Log error but don't fail the cancellation
            logger.error(f"Failed to disable Paystack subscription auto-renewal: {e}")

    return {
        "message": "Subscription scheduled for cancellation at period end",
        "cancellation_date": now,
        "access_until": subscription.billing_cycle_end,
        "cancel_at_period_end": True,
        "impact": {
            "scheduled_posts_count": impact["scheduled_posts_count"],
            "connected_accounts_count": len(impact["connected_accounts"]),
            "features_lost": impact["features_lost"],
            "downgrade_date": subscription.billing_cycle_end,
            "warning": f"Your subscription will remain active until {subscription.billing_cycle_end.strftime('%B %d, %Y')}. "
                      f"After this date, you'll be downgraded to Free plan. "
                      f"{impact['scheduled_posts_count']} scheduled posts will be cancelled and "
                      f"{len(impact['connected_accounts'])} social accounts will be disconnected."
        }
    }


@router.post("/cancel-downgrade")
async def cancel_downgrade(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Cancel a scheduled downgrade.

    If user has scheduled a downgrade (downgrade_to field set),
    this removes it and keeps them on their current plan.
    """
    subscriptions_collection = db.subscriptions

    # Find active subscription with scheduled downgrade
    subscription = await subscriptions_collection.find_one({
        "user_id": PyObjectId(current_user["_id"]),
        "status": SubscriptionStatus.ACTIVE,
        "downgrade_to": {"$exists": True, "$ne": None}
    })

    if not subscription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No scheduled downgrade found"
        )

    # Get plan info for messaging
    current_plan = subscription.get("plan_type")
    downgrade_to = subscription.get("downgrade_to")
    billing_cycle_end = subscription.get("billing_cycle_end")

    # Remove downgrade_to field
    await subscriptions_collection.update_one(
        {"_id": subscription["_id"]},
        {
            "$unset": {"downgrade_to": ""},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

    logger.info(f"Cancelled downgrade for user {current_user['_id']}: {current_plan} -> {downgrade_to}")

    # Send confirmation email
    try:
        from app.services.email_service import EmailService
        email_service = EmailService()
        await email_service.send_downgrade_cancellation_email(
            to_email=current_user["email"],
            user_name=current_user.get("name", current_user["email"]),
            current_plan=current_plan,
            cancelled_downgrade_to=downgrade_to,
            billing_cycle_end=billing_cycle_end
        )
    except Exception as e:
        logger.error(f"Failed to send downgrade cancellation email: {e}")
        # Don't fail the request if email fails

    return {
        "message": f"Downgrade cancelled. You'll remain on {current_plan.upper()} plan",
        "status": "success",
        "current_plan": current_plan,
        "cancelled_downgrade_to": downgrade_to
    }


@router.post("/reactivate-subscription")
async def reactivate_subscription(
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Reactivate a subscription that was scheduled for cancellation.

    This removes the cancel_at_period_end flag and re-enables auto-renewal.
    Only works if the subscription is still active (before the billing cycle ends).
    """
    subscriptions_collection = db.subscriptions

    # Find subscription marked for cancellation
    subscription_doc = await subscriptions_collection.find_one({
        "user_id": PyObjectId(current_user["_id"]),
        "status": SubscriptionStatus.ACTIVE,
        "cancel_at_period_end": True
    })

    if not subscription_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found scheduled for cancellation. Your subscription may have already ended or been fully cancelled."
        )

    subscription = Subscription(**subscription_doc)

    # Check if billing cycle has already ended
    if subscription.billing_cycle_end and datetime.utcnow() > subscription.billing_cycle_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your subscription billing period has ended. Please create a new subscription instead."
        )

    # Remove cancellation flag
    now = datetime.utcnow()
    await subscriptions_collection.update_one(
        {"_id": subscription.id},
        {
            "$set": {
                "cancel_at_period_end": False,
                "cancelled_at": None,
                "cancellation_reason": None,
                "updated_at": now
            }
        }
    )

    # Note: Re-enabling auto-renewal on Paystack would require calling their API
    # This depends on whether Paystack allows re-enabling disabled subscriptions
    # For now, we just update our database. User may need to create new subscription
    # if Paystack subscription was fully disabled.

    logger.info(f"Reactivated subscription for user {current_user['_id']}, plan: {subscription.plan_type}")

    # Send reactivation confirmation email
    try:
        from app.services.email_service import EmailService
        email_service = EmailService()
        await email_service.send_subscription_reactivation_email(
            to_email=current_user["email"],
            user_name=current_user.get("name", current_user["email"]),
            plan_type=subscription.plan_type,
            billing_cycle_end=subscription.billing_cycle_end,
            words_limit=subscription.words_limit
        )
    except Exception as e:
        logger.error(f"Failed to send reactivation email: {e}")
        # Don't fail the request if email fails

    return {
        "message": "Subscription reactivated successfully",
        "plan_type": subscription.plan_type,
        "billing_cycle_end": subscription.billing_cycle_end,
        "status": "active",
        "cancel_at_period_end": False
    }


# ========== Organization Billing Endpoints ==========


@router.get("/organizations/{org_id}/subscription", response_model=SubscriptionInfo)
async def get_organization_subscription(
    org_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get organization's subscription information.

    Only organization OWNERS can access this endpoint.
    """
    # Import here to avoid circular dependency
    from app.api.v1.organizations import require_owner

    # Verify user is organization owner (will raise 403 if not)
    await require_owner(org_id, current_user, db)

    subscriptions_collection = db.subscriptions
    org_object_id = ObjectId(org_id)

    # Find active organization subscription
    subscription_doc = await subscriptions_collection.find_one({
        "organization_id": org_object_id,
        "status": {"$in": [SubscriptionStatus.ACTIVE, SubscriptionStatus.PENDING]}
    })

    if not subscription_doc:
        # Count existing usage for this organization
        posts_collection = db.posts
        existing_posts = await posts_collection.find({"organization_id": org_object_id}).to_list(None)
        existing_words_used = sum(post.get("word_count", 0) for post in existing_posts)
        existing_posts_count = len(existing_posts)

        # Create a free plan subscription for the organization with actual usage
        from app.models.billing import get_post_limit_for_plan
        post_limit = get_post_limit_for_plan(PlanType.FREE)

        new_subscription = Subscription(
            user_id=current_user["_id"],  # Creator/owner ID for reference
            organization_id=org_object_id,
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=existing_posts_count,
            posts_limit=post_limit,
            words_used=existing_words_used,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE].get("word_limit", 0)  # Deprecated
        )

        await subscriptions_collection.insert_one(new_subscription.dict())

        return SubscriptionInfo(
            plan_type=PlanType.FREE,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=existing_posts_count,
            posts_limit=post_limit,
            words_used=existing_words_used,
            words_limit=PLAN_DEFINITIONS[PlanType.FREE].get("word_limit", 0)
        )

    subscription = Subscription(**subscription_doc)

    # Check if subscription should be expired
    now = datetime.utcnow()
    if subscription.cancel_at_period_end and subscription.billing_cycle_end and now > subscription.billing_cycle_end:
        await subscriptions_collection.update_one(
            {"_id": subscription.id},
            {
                "$set": {
                    "status": SubscriptionStatus.CANCELLED,
                    "updated_at": now
                }
            }
        )
        subscription.status = SubscriptionStatus.CANCELLED

    return SubscriptionInfo(
        plan_type=subscription.plan_type,
        status=subscription.status,
        posts_generated=subscription.posts_generated,
        posts_limit=subscription.posts_limit,
        words_used=subscription.words_used,
        words_limit=subscription.words_limit,
        billing_cycle_start=subscription.billing_cycle_start,
        billing_cycle_end=subscription.billing_cycle_end,
        paystack_customer_code=subscription.paystack_customer_code,
        paystack_subscription_code=subscription.paystack_subscription_code,
        next_billing_date=subscription.next_billing_date,
        amount=float(subscription.amount) if subscription.amount else None,
        currency=subscription.currency,
        cancel_at_period_end=subscription.cancel_at_period_end,
        downgrade_to=subscription.downgrade_to
    )


@router.get("/organizations/{org_id}/usage", response_model=UsageInfo)
async def get_organization_usage(
    org_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get organization's usage information.

    Only organization members can access this endpoint.
    """
    from app.api.v1.organizations import require_member

    # Verify user is organization member
    await require_member(org_id, current_user, db)

    subscription_info = await get_organization_subscription(org_id, current_user, db)

    # Calculate post-based usage (primary)
    if subscription_info.posts_limit == -1:
        posts_remaining = -1  # Unlimited
        usage_percentage = 0.0  # No limit, so no percentage
    else:
        posts_remaining = max(0, subscription_info.posts_limit - subscription_info.posts_generated)
        usage_percentage = (subscription_info.posts_generated / subscription_info.posts_limit * 100) if subscription_info.posts_limit > 0 else 0

    # Calculate word-based usage (deprecated, for backward compatibility)
    if subscription_info.words_limit == -1 or subscription_info.words_limit == 0:
        words_remaining = 0
    else:
        words_remaining = max(0, subscription_info.words_limit - subscription_info.words_used)

    return UsageInfo(
        posts_generated=subscription_info.posts_generated,
        posts_limit=subscription_info.posts_limit,
        posts_remaining=posts_remaining,
        words_used=subscription_info.words_used,
        words_limit=subscription_info.words_limit,
        words_remaining=words_remaining,
        usage_percentage=round(usage_percentage, 1)
    )


@router.post("/organizations/{org_id}/checkout", response_model=CreateCheckoutResponse)
async def create_organization_checkout(
    org_id: str,
    request: CreateCheckoutRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Create a Paystack checkout session for organization subscription.

    Only organization OWNERS can access this endpoint.

    Security measures:
    - Prevents resubscribing during active billing cycle
    - Blocks orgs with cancel_at_period_end from resubscribing until cycle ends
    - Prevents payment gaming/fraud
    """
    from app.api.v1.organizations import require_owner

    # Verify user is organization owner
    await require_owner(org_id, current_user, db)

    if request.plan_type == PlanType.FREE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create checkout for free plan"
        )

    subscriptions_collection = db.subscriptions
    org_object_id = ObjectId(org_id)

    # Check for existing active subscription
    existing_subscription = await subscriptions_collection.find_one({
        "organization_id": org_object_id,
        "status": SubscriptionStatus.ACTIVE,
        "$or": [
            {"cancel_at_period_end": False},
            {"cancel_at_period_end": True}
        ]
    })

    if existing_subscription:
        subscription = Subscription(**existing_subscription)
        requested_plan = request.plan_type

        # Check if this is an upgrade
        current_tier = PLAN_HIERARCHY.get(subscription.plan_type, 0)
        requested_tier = PLAN_HIERARCHY.get(requested_plan, 0)
        is_upgrade = requested_tier > current_tier

        # ALLOW UPGRADES
        if is_upgrade:
            logger.info(f"Organization {org_id} upgrading from {subscription.plan_type} to {requested_plan}")

        # HANDLE DOWNGRADES: Schedule for end of billing period
        elif requested_tier < current_tier:
            logger.info(f"Organization {org_id} downgrading from {subscription.plan_type} to {requested_plan}")

            await subscriptions_collection.update_one(
                {"_id": subscription.id},
                {
                    "$set": {
                        "downgrade_to": requested_plan,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            plan_info = PLAN_DEFINITIONS[requested_plan]

            # Send email to organization owner
            from app.services.email_service import EmailService
            email_service = EmailService()
            try:
                # Get organization name
                org_doc = await db.organizations.find_one({"_id": org_object_id})
                org_name = org_doc.get("name", "Organization") if org_doc else "Organization"

                await email_service.send_downgrade_scheduled_email(
                    to_email=current_user["email"],
                    user_name=current_user.get("name", ""),
                    current_plan=subscription.plan_type,
                    new_plan=requested_plan,
                    effective_date=subscription.billing_cycle_end,
                    organization_name=org_name
                )
                logger.info(f"Sent organization downgrade scheduled email to {current_user['email']}")
            except Exception as e:
                logger.error(f"Failed to send downgrade scheduled email: {e}")

            return {
                "message": f"Downgrade to {plan_info['name']} scheduled for organization",
                "status": "success",
                "downgrade_scheduled": True,
                "effective_date": subscription.billing_cycle_end.isoformat() if subscription.billing_cycle_end else None,
                "current_plan": subscription.plan_type,
                "downgrade_to": requested_plan,
                "billing_cycle_end": subscription.billing_cycle_end.isoformat() if subscription.billing_cycle_end else None,
            }

        # BLOCK SAME PLAN resubscription
        elif requested_tier == current_tier:
            if subscription.cancel_at_period_end:
                if subscription.billing_cycle_end and datetime.utcnow() < subscription.billing_cycle_end:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Organization already has an active subscription that runs until "
                            f"{subscription.billing_cycle_end.strftime('%B %d, %Y')}. "
                            f"Cannot subscribe to the same plan until current billing period ends."
                        )
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Organization already has an active {subscription.plan_type.upper()} subscription. "
                        f"To upgrade, choose a higher tier plan. To cancel, use the cancellation option."
                    )
                )

    plan_info = PLAN_DEFINITIONS[request.plan_type]

    # Get organization details for Paystack customer
    org_doc = await db.organizations.find_one({"_id": org_object_id})
    if not org_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    org_name = org_doc.get("name", "Organization")
    org_slug = org_doc.get("slug", org_id)

    # Initialize Paystack transaction for organization
    paystack_service = PaystackService()

    # Use organization slug + current user email for Paystack customer
    customer_email = f"{org_slug}+{current_user['email']}"

    try:
        # Create/get Paystack customer for organization
        customer_code = await paystack_service.create_customer(
            email=customer_email,
            first_name=org_name,
            last_name="(Organization)"
        )

        # Initialize transaction
        amount = float(plan_info["price"]) * 100  # Convert to kobo
        reference = f"org_{org_id}_{secrets.token_urlsafe(16)}"

        transaction_data = await paystack_service.initialize_transaction(
            email=customer_email,
            amount=int(amount),
            reference=reference,
            plan_code=plan_info.get("paystack_plan_code"),
            metadata={
                "organization_id": org_id,
                "organization_name": org_name,
                "plan_type": request.plan_type,
                "user_id": str(current_user["_id"]),
                "user_email": current_user["email"]
            }
        )

        # Create pending subscription
        new_subscription = Subscription(
            user_id=current_user["_id"],  # Creator for reference
            organization_id=org_object_id,
            plan_type=request.plan_type,
            status=SubscriptionStatus.PENDING,
            posts_generated=0,
            posts_limit=get_post_limit_for_plan(request.plan_type),
            words_used=0,
            words_limit=plan_info["word_limit"],
            paystack_customer_code=customer_code,
            amount=plan_info["price"],
            currency=plan_info.get("currency", "ZAR")
        )

        result = await subscriptions_collection.insert_one(new_subscription.dict())

        # Create payment transaction record
        transaction = PaymentTransaction(
            user_id=current_user["_id"],
            organization_id=org_object_id,
            reference=reference,
            amount=plan_info["price"],
            currency=plan_info.get("currency", "ZAR"),
            status="pending",
            plan_type=request.plan_type,
            paystack_reference=transaction_data.get("reference")
        )

        await db.payment_transactions.insert_one(transaction.dict())

        return CreateCheckoutResponse(
            checkout_url=transaction_data["authorization_url"],
            reference=reference
        )

    except Exception as e:
        logger.error(f"Failed to create organization checkout: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create checkout session: {str(e)}"
        )


@router.post("/organizations/{org_id}/cancel-subscription")
async def cancel_organization_subscription(
    org_id: str,
    request: CancelSubscriptionRequest,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Cancel organization subscription with grace period until billing cycle ends.

    Only organization OWNERS can access this endpoint.
    """
    from app.api.v1.organizations import require_owner

    # Verify user is organization owner
    await require_owner(org_id, current_user, db)

    subscriptions_collection = db.subscriptions
    org_object_id = ObjectId(org_id)

    # Find active subscription
    subscription_doc = await subscriptions_collection.find_one({
        "organization_id": org_object_id,
        "status": SubscriptionStatus.ACTIVE
    })

    if not subscription_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found for this organization"
        )

    subscription = Subscription(**subscription_doc)

    if subscription.cancel_at_period_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subscription is already scheduled for cancellation"
        )

    # Mark for cancellation at period end
    now = datetime.utcnow()
    await subscriptions_collection.update_one(
        {"_id": subscription.id},
        {
            "$set": {
                "cancel_at_period_end": True,
                "cancelled_at": now,
                "cancellation_reason": request.reason,
                "updated_at": now
            }
        }
    )

    # Disable auto-renewal on Paystack
    if subscription.paystack_subscription_code:
        try:
            paystack_service = PaystackService()
            await paystack_service.disable_subscription(subscription.paystack_subscription_code)
            logger.info(f"Disabled auto-renewal for organization Paystack subscription: {subscription.paystack_subscription_code}")
        except Exception as e:
            logger.error(f"Failed to disable Paystack subscription auto-renewal: {e}")

    # Get organization details for email
    org_doc = await db.organizations.find_one({"_id": org_object_id})
    org_name = org_doc.get("name", "Organization") if org_doc else "Organization"

    # Send cancellation confirmation email
    try:
        from app.services.email_service import EmailService
        email_service = EmailService()
        await email_service.send_cancellation_confirmation_email(
            to_email=current_user["email"],
            user_name=current_user.get("name", ""),
            plan_type=subscription.plan_type,
            cancellation_date=subscription.billing_cycle_end,
            reason=request.reason,
            organization_name=org_name
        )
    except Exception as e:
        logger.error(f"Failed to send cancellation email: {e}")

    return {
        "message": f"Organization subscription scheduled for cancellation at period end",
        "cancellation_date": now,
        "access_until": subscription.billing_cycle_end,
        "cancel_at_period_end": True,
        "organization_name": org_name
    }


@router.get("/organizations/{org_id}/history", response_model=List[BillingHistoryItem])
async def get_organization_billing_history(
    org_id: str,
    current_user: dict = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get organization's billing history.

    Only organization OWNERS can access this endpoint.
    """
    from app.api.v1.organizations import require_owner

    # Verify user is organization owner
    await require_owner(org_id, current_user, db)

    transactions_collection = db.payment_transactions
    org_object_id = ObjectId(org_id)

    transactions = await transactions_collection.find({
        "organization_id": org_object_id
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
            description=f"{PLAN_DEFINITIONS[transaction.plan_type]['name']} Plan (Organization)"
        ))

    return history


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
        # Handle successful payment (initial purchase or renewal)
        await _handle_payment_success(event_data["data"])
    elif event_type == "invoice.payment_failed":
        # Handle failed renewal payment
        await _handle_payment_failed(event_data["data"])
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

    Handles both:
    1. Initial subscription purchase (new transaction)
    2. Subscription renewal (existing subscription)
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        db = get_database()
        transactions_collection = db.payment_transactions
        subscriptions_collection = db.subscriptions

        # Extract payment details
        reference = payment_data.get("reference")
        amount = payment_data.get("amount", 0) / 100  # Convert from cents/kobo
        customer_email = payment_data.get("customer", {}).get("email")
        customer_code = payment_data.get("customer", {}).get("customer_code")
        subscription_code = payment_data.get("metadata", {}).get("subscription_code") or payment_data.get("plan", {}).get("subscription_code")

        logger.info(f"Processing payment success for reference: {reference}, subscription_code: {subscription_code}")

        # Idempotency guard: reject duplicate webhook deliveries by reference
        if reference:
            existing_txn = await transactions_collection.find_one({"reference": reference, "status": PaymentStatus.SUCCESS})
            if existing_txn:
                logger.info(f"Duplicate webhook detected for reference: {reference} - skipping")
                return

        # Check if this is a renewal (subscription already exists with this subscription_code)
        if subscription_code:
            existing_subscription = await subscriptions_collection.find_one({
                "paystack_subscription_code": subscription_code,
                "status": SubscriptionStatus.ACTIVE
            })

            if existing_subscription:
                # This is a RENEWAL - reset usage and extend billing cycle
                logger.info(f"Processing subscription renewal for: {subscription_code}")

                now = datetime.utcnow()
                billing_cycle_start = now
                billing_cycle_end = now + timedelta(days=30)

                await subscriptions_collection.update_one(
                    {"_id": existing_subscription["_id"]},
                    {
                        "$set": {
                            "postsGenerated": 0,  # Reset monthly usage (post-based)
                            "words_used": 0,  # Reset word-based usage
                            "billing_cycle_start": billing_cycle_start,
                            "billing_cycle_end": billing_cycle_end,
                            "next_billing_date": billing_cycle_end,
                            "cancel_at_period_end": False,  # Clear cancellation flag on successful renewal
                            "updated_at": now
                        }
                    }
                )

                logger.info(f"✅ Subscription renewed for: {subscription_code}. Usage reset, cycle extended to {billing_cycle_end}")

                # Create transaction record for the renewal
                renewal_transaction = PaymentTransaction(
                    user_id=existing_subscription["user_id"],
                    subscription_id=existing_subscription["_id"],
                    reference=reference,
                    amount=amount,
                    currency=existing_subscription.get("currency", "ZAR"),
                    status=PaymentStatus.SUCCESS,
                    plan_type=existing_subscription["plan_type"],
                    paystack_reference=reference,
                    paystack_transaction_id=str(payment_data["id"]) if payment_data.get("id") is not None else None,
                    paystack_customer_code=customer_code,
                    payment_method=payment_data.get("channel"),
                    gateway_response=payment_data.get("gateway_response"),
                    paid_at=now,
                    webhook_data=payment_data
                )

                await transactions_collection.insert_one(renewal_transaction.dict())
                logger.info(f"✅ Renewal transaction created for reference: {reference}")

                # Send renewal confirmation email
                try:
                    users_collection = db.users
                    user_doc = await users_collection.find_one({"_id": existing_subscription["user_id"]})
                    if user_doc:
                        user_email = user_doc.get("email")
                        user_name = user_doc.get("name", "User")
                        plan_name = existing_subscription["plan_type"].title()

                        next_renewal = existing_subscription.get("billing_cycle_end", datetime.utcnow() + timedelta(days=30))

                        await email_service.send_subscription_renewal_email(
                            to_email=user_email,
                            user_name=user_name,
                            plan_name=plan_name,
                            amount=amount,
                            renewal_date=next_renewal.strftime("%B %d, %Y"),
                            currency=existing_subscription.get("currency", "ZAR")
                        )
                        logger.info(f"Renewal confirmation email sent to {user_email}")
                except Exception as e:
                    logger.error(f"Failed to send renewal confirmation email: {e}")

                return

        # If not a renewal, handle as new subscription purchase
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
                    "paystack_transaction_id": str(payment_data["id"]) if payment_data.get("id") is not None else None,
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

        # EPSILON-05: Double-check no active subscription was created by a concurrent webhook
        active_count = await subscriptions_collection.count_documents(
            {"user_id": user_id, "status": SubscriptionStatus.ACTIVE}
        )
        if active_count > 0:
            logger.warning(f"Race condition detected: {active_count} active subscriptions for user {user_id} after cancellation. Skipping duplicate creation.")
            return

        # Create new subscription
        now = datetime.utcnow()
        billing_cycle_start = now
        billing_cycle_end = now + timedelta(days=30)

        subscription = Subscription(
            user_id=user_id,
            plan_type=plan_type,
            status=SubscriptionStatus.ACTIVE,
            posts_generated=0,
            posts_limit=get_post_limit_for_plan(plan_type),
            words_limit=get_word_limit_for_plan(plan_type),
            billing_cycle_start=billing_cycle_start,
            billing_cycle_end=billing_cycle_end,
            amount=float(plan_info["price"]),
            currency=transaction.currency,
            next_billing_date=billing_cycle_end,
            paystack_customer_code=customer_code,
            paystack_plan_code=plan_info.get("paystack_plan_code")
        )

        await subscriptions_collection.insert_one(subscription.dict())

        # Update user's plan field to match new subscription
        users_collection = db.users
        user_doc = await users_collection.find_one({"_id": user_id})
        old_plan = user_doc.get("plan", "free") if user_doc else "free"

        await users_collection.update_one(
            {"_id": user_id},
            {"$set": {"plan": plan_type, "updated_at": now}}
        )

        # Track user upgrade event (only for plan changes, not renewals)
        if old_plan != plan_type:
            analytics_service.track(
                user_id=str(user_id),
                event="user_upgraded",
                properties={
                    "from_plan": old_plan,
                    "to_plan": plan_type,
                    "amount": amount,
                    "currency": transaction.currency,
                    "payment_method": payment_data.get("channel", "unknown"),
                    "is_upgrade": True,
                    "billing_cycle_days": 30,
                    "source": "webhook"
                }
            )

        logger.info(f"✅ Subscription activated for user {user_id}: {plan_type} ({transaction.currency} {amount})")

        # Send confirmation email to user
        try:
            users_collection = db.users
            user_doc = await users_collection.find_one({"_id": user_id})
            if user_doc:
                user_email = user_doc.get("email")
                user_name = user_doc.get("name", "User")

                await email_service.send_subscription_started_email(
                    to_email=user_email,
                    user_name=user_name,
                    plan_name=plan_type.title(),
                    amount=amount,
                    currency=transaction.currency
                )
                logger.info(f"Subscription started email sent to {user_email}")
        except Exception as e:
            logger.error(f"Failed to send subscription started email: {e}")

    except Exception as e:
        logger.error(f"Error handling payment success: {e}", exc_info=True)


async def _handle_payment_failed(payment_data: dict):
    """
    Handle failed payment webhook (e.g., failed renewal).

    When a renewal payment fails, the subscription should be cancelled.
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        db = get_database()
        subscriptions_collection = db.subscriptions

        reference = payment_data.get("reference")
        customer_code = payment_data.get("customer", {}).get("customer_code")
        subscription_code = payment_data.get("metadata", {}).get("subscription_code")

        logger.warning(f"Processing failed payment for reference: {reference}, subscription: {subscription_code}")

        # If this is a subscription renewal failure, mark as PAST_DUE (grace period)
        # EPSILON-06: Don't immediately cancel - give the user a retry window
        if subscription_code:
            # Check current status - only transition ACTIVE → PAST_DUE
            existing = await subscriptions_collection.find_one(
                {"paystack_subscription_code": subscription_code}
            )

            result = None
            if existing and existing.get("status") == SubscriptionStatus.ACTIVE:
                result = await subscriptions_collection.update_one(
                    {"paystack_subscription_code": subscription_code},
                    {
                        "$set": {
                            "status": SubscriptionStatus.PAST_DUE,
                            "payment_failed_at": datetime.utcnow(),
                            "cancellation_reason": "Payment failed - grace period active",
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
                if result.modified_count > 0:
                    logger.info(f"Subscription moved to PAST_DUE (grace period): {subscription_code}")
            elif existing and existing.get("status") == SubscriptionStatus.PAST_DUE:
                # Second failure - now cancel
                result = await subscriptions_collection.update_one(
                    {"paystack_subscription_code": subscription_code},
                    {
                        "$set": {
                            "status": SubscriptionStatus.CANCELLED,
                            "cancelled_at": datetime.utcnow(),
                            "cancellation_reason": "Payment failed after grace period",
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
                if result.modified_count > 0:
                    logger.info(f"Subscription CANCELLED after second payment failure: {subscription_code}")

            if result and result.modified_count > 0:

                # Send payment failure email to user
                try:
                    # Get subscription details to find user and plan info
                    subscription_doc = await subscriptions_collection.find_one(
                        {"paystack_subscription_code": subscription_code}
                    )

                    if subscription_doc:
                        users_collection = db.users
                        user_doc = await users_collection.find_one({"_id": subscription_doc["user_id"]})

                        if user_doc:
                            user_email = user_doc.get("email")
                            user_name = user_doc.get("name", "User")
                            plan_name = subscription_doc["plan_type"].title()
                            amount = subscription_doc.get("amount", 0)
                            currency = subscription_doc.get("currency", "ZAR")

                            # Calculate retry date (usually 3-7 days, using 3 as default)
                            retry_date = (datetime.utcnow() + timedelta(days=3)).strftime("%B %d, %Y")

                            await email_service.send_payment_failure_email(
                                to_email=user_email,
                                user_name=user_name,
                                plan_name=plan_name,
                                amount=amount,
                                retry_date=retry_date,
                                currency=currency
                            )
                            logger.info(f"Payment failure email sent to {user_email}")
                except Exception as e:
                    logger.error(f"Failed to send payment failure email: {e}")
            else:
                logger.warning(f"No subscription found to cancel for: {subscription_code}")

    except Exception as e:
        logger.error(f"Error handling payment failure: {e}", exc_info=True)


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
        db = get_database()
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

    Called when a subscription is disabled on Paystack side (auto-renewal turned off).
    We mark it with cancel_at_period_end=True so it stays active until billing cycle ends.
    """
    import logging
    logger = logging.getLogger(__name__)

    try:
        subscription_code = subscription_data.get("subscription_code")

        logger.info(f"Processing subscription disable/cancellation: {subscription_code}")

        db = get_database()
        subscriptions_collection = db.subscriptions

        # Find subscription to get user_id and billing_cycle_end
        subscription_doc = await subscriptions_collection.find_one({
            "paystack_subscription_code": subscription_code
        })

        if not subscription_doc:
            logger.warning(f"Subscription not found for code: {subscription_code}")
            return

        # Mark for cancellation at period end (don't cancel immediately)
        result = await subscriptions_collection.update_one(
            {"paystack_subscription_code": subscription_code},
            {
                "$set": {
                    "cancel_at_period_end": True,  # Mark for cancellation at period end
                    "status": SubscriptionStatus.ACTIVE,  # Keep active until period ends
                    "cancelled_at": datetime.utcnow(),
                    "cancellation_reason": "Cancelled via Paystack webhook",
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.modified_count > 0:
            billing_cycle_end = subscription_doc.get("billing_cycle_end")
            logger.info(
                f"✅ Subscription marked for cancellation at period end: {subscription_code}. "
                f"Will expire at: {billing_cycle_end}"
            )
        else:
            logger.warning(f"Failed to update subscription for: {subscription_code}")

    except Exception as e:
        logger.error(f"Error handling subscription cancellation: {e}", exc_info=True)