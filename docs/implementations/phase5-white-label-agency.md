# Phase 5: White-Label & Client Management

## Overview

Phase 5 adds white-label capabilities and client sub-account management for agencies. This enables agencies to:
- Brand the platform with their logo, colors, and custom domain
- Manage multiple client workspaces in isolation
- Allocate usage quotas per client
- Charge clients under their own brand

## Features Implemented

### 1. Organization Branding (`OrganizationBranding` model)

**Purpose**: Allow agencies to customize the platform appearance.

**Fields**:
- `logo_url` - Custom logo URL
- `primary_color` - Primary brand color (hex)
- `secondary_color` - Secondary brand color (hex)
- `custom_css` - Advanced CSS customization (max 10KB)
- `favicon_url` - Custom favicon

**Example**:
```json
{
  "logo_url": "https://cdn.agency.com/logo.png",
  "primary_color": "#2563eb",
  "secondary_color": "#1e40af",
  "custom_css": ".button { border-radius: 8px; }",
  "favicon_url": "https://cdn.agency.com/favicon.ico"
}
```

### 2. Client Sub-Accounts (`Client` model)

**Purpose**: Enable agencies to manage multiple client workspaces.

**Key Features**:
- **Isolated Workspaces**: Each client's content is separate
- **Quota Management**: Allocate posts quota per client
- **WordPress Integration**: Client-specific WordPress site connections
- **Usage Tracking**: Monitor usage per client

**Client Model**:
```python
class Client(BaseModel):
    id: ObjectId
    organization_id: ObjectId  # Parent agency
    name: str
    slug: str  # URL-friendly identifier
    
    # Isolation
    isolated_workspace: bool = True
    
    # Quota management
    posts_quota: Optional[int]  # None = share org quota
    posts_used: int = 0
    
    # WordPress sites (client-specific)
    wordpress_sites: List[str]
    
    # Metadata
    created_by: ObjectId
    created_at: datetime
    updated_at: datetime
    archived: bool = False
```

### 3. Custom Domain Support

**Purpose**: Agencies can use their own domain (e.g., `content.agency.com`).

**DNS Configuration**:
```
CNAME: content.agency.com → app.serelo.com
```

**Verification**: Automatic SSL via Let's Encrypt

### 4. White-Label API Endpoints

#### Branding Management

**GET `/api/v1/white-label/organizations/{org_id}/branding`**
Get current branding configuration.

**Response**:
```json
{
  "logo_url": "https://cdn.agency.com/logo.png",
  "primary_color": "#2563eb",
  "secondary_color": "#1e40af",
  "custom_css": ".button { border-radius: 8px; }",
  "favicon_url": "https://cdn.agency.com/favicon.ico",
  "custom_domain": "content.agency.com",
  "white_label_enabled": true
}
```

**PUT `/api/v1/white-label/organizations/{org_id}/branding`**
Update branding configuration.

**Request**:
```json
{
  "logo_url": "https://cdn.agency.com/new-logo.png",
  "primary_color": "#1d4ed8",
  "secondary_color": "#1e40af"
}
```

**Permissions**: Organization OWNER only, requires AGENCY tier

**PUT `/api/v1/white-label/organizations/{org_id}/custom-domain`**
Set custom domain.

**Request**:
```json
{
  "domain": "content.agency.com"
}
```

**Permissions**: Organization OWNER only, requires AGENCY tier

#### Client Management

**GET `/api/v1/white-label/organizations/{org_id}/clients`**
List all clients for an organization.

**Query Parameters**:
- `include_archived` (bool): Include archived clients (default: false)

**Response**:
```json
[
  {
    "id": "client_123",
    "organization_id": "org_456",
    "name": "Acme Corp",
    "slug": "acme-corp",
    "isolated_workspace": true,
    "posts_quota": 50,
    "posts_used": 12,
    "wordpress_sites": ["site_789"],
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-15T10:30:00Z",
    "archived": false
  }
]
```

**POST `/api/v1/white-label/organizations/{org_id}/clients`**
Create new client sub-account.

**Request**:
```json
{
  "name": "Acme Corp",
  "slug": "acme-corp",  // Optional, auto-generated from name
  "isolated_workspace": true,
  "posts_quota": 50  // Optional, null = share org quota
}
```

**Permissions**: OWNER or EDITOR, requires AGENCY tier

**GET `/api/v1/white-label/organizations/{org_id}/clients/{client_id}`**
Get client details.

**PATCH `/api/v1/white-label/organizations/{org_id}/clients/{client_id}`**
Update client details.

**Request**:
```json
{
  "name": "Acme Corporation",  // Optional
  "posts_quota": 75,  // Optional
  "archived": false  // Optional
}
```

**DELETE `/api/v1/white-label/organizations/{org_id}/clients/{client_id}`**
Delete client (and all associated content).

**Permissions**: OWNER only

### 5. AGENCY Tier Pricing

**Plan Details**:
- **Price**: R4,499/month (~$224 USD)
- **Pricing Strategy**: 50% markup over BUSINESS tier
- **Post Limit**: Unlimited (fair-use: ~1,000 posts/month)
- **Max Words per Post**: 10,000
- **Max Users**: 20
- **WordPress Sites**: Unlimited

**Features Included**:
```python
{
    "name": "Agency",
    "price": Decimal("4499.00"),  # R4,499/month
    "white_label_enabled": True,
    "features": [
        "Everything in Business, plus:",
        "White-label branding",
        "Custom logo & colors",
        "Custom domain",
        "Client management dashboard",
        "Isolated client workspaces",
        "Client quota management",
        "Advanced approval workflows",
        "Dedicated account manager",
        "Full API access",
        "Priority phone + email support"
    ]
}
```

## Database Schema

### Organizations Collection
```javascript
{
  _id: ObjectId,
  name: "Acme Marketing Agency",
  slug: "acme-marketing",
  
  // White-label settings
  branding: {
    logo_url: "https://cdn.agency.com/logo.png",
    primary_color: "#2563eb",
    secondary_color: "#1e40af",
    custom_css: ".button { border-radius: 8px; }",
    favicon_url: "https://cdn.agency.com/favicon.ico"
  },
  custom_domain: "content.agency.com",
  white_label_enabled: true,
  
  // Other fields...
  created_by: ObjectId,
  created_at: ISODate,
  updated_at: ISODate
}
```

### Clients Collection (New)
```javascript
{
  _id: ObjectId,
  organization_id: ObjectId,  // Parent agency
  name: "Acme Corp",
  slug: "acme-corp",
  
  // Workspace isolation
  isolated_workspace: true,
  
  // Quota management
  posts_quota: 50,  // Allocated from org quota
  posts_used: 12,   // Current usage
  
  // WordPress integration
  wordpress_sites: [ObjectId("site_123")],
  
  // Metadata
  created_by: ObjectId,
  created_at: ISODate,
  updated_at: ISODate,
  archived: false
}
```

## Integration Examples

### Check White-Label Enablement

```python
from app.api.v1.white_label import require_white_label_enabled

# In your endpoint
org = await require_white_label_enabled(organization_id)

# Raises 403 if not enabled:
# {
#   "code": "WHITE_LABEL_NOT_ENABLED",
#   "message": "Please upgrade to Agency tier"
# }
```

### Create Client with Quota

```python
from app.db.mongodb import get_database

db = get_database()

# Create client
client_doc = {
    "organization_id": ObjectId(org_id),
    "name": "Acme Corp",
    "slug": "acme-corp",
    "isolated_workspace": True,
    "posts_quota": 50,  # Allocate 50 posts
    "posts_used": 0,
    "wordpress_sites": [],
    "created_by": ObjectId(user_id),
    "created_at": datetime.utcnow(),
    "updated_at": datetime.utcnow(),
    "archived": False
}

result = await db.clients.insert_one(client_doc)
client_id = result.inserted_id
```

### Track Client Usage

```python
# When client generates content
await db.clients.update_one(
    {"_id": ObjectId(client_id)},
    {
        "$inc": {"posts_used": 1},
        "$set": {"updated_at": datetime.utcnow()}
    }
)

# Check quota
client = await db.clients.find_one({"_id": ObjectId(client_id)})

if client["posts_quota"] is not None:
    if client["posts_used"] >= client["posts_quota"]:
        raise HTTPException(
            status_code=429,
            detail="Client quota exceeded"
        )
```

### Apply Custom Branding

**Frontend Integration**:
```typescript
// Fetch branding for organization
const { data: branding } = await fetch(
  `/api/v1/white-label/organizations/${orgId}/branding`,
  { headers: { Authorization: `Bearer ${token}` } }
);

// Apply branding
if (branding.white_label_enabled) {
  // Logo
  document.querySelector('.logo').src = branding.logo_url;
  
  // Colors
  document.documentElement.style.setProperty('--primary-color', branding.primary_color);
  document.documentElement.style.setProperty('--secondary-color', branding.secondary_color);
  
  // Custom CSS
  if (branding.custom_css) {
    const style = document.createElement('style');
    style.textContent = branding.custom_css;
    document.head.appendChild(style);
  }
  
  // Favicon
  const favicon = document.querySelector('link[rel="icon"]');
  favicon.href = branding.favicon_url;
}
```

## Production Deployment

### MongoDB Indexes

```javascript
// Clients collection
db.clients.createIndex({ organization_id: 1, slug: 1 }, { unique: true })
db.clients.createIndex({ organization_id: 1, archived: 1 })
db.clients.createIndex({ created_at: -1 })

// Organizations - custom domains
db.organizations.createIndex({ custom_domain: 1 }, { unique: true, sparse: true })
```

### DNS Configuration

For agencies using custom domains:

1. **Add CNAME Record**:
   ```
   Host: content (or subdomain of choice)
   Type: CNAME
   Value: app.serelo.com
   TTL: 3600
   ```

2. **SSL Certificate**: Automatic via Let's Encrypt (handled by infrastructure)

3. **Verification**: Domain becomes active after DNS propagation (24-48 hours)

### Billing Integration

**Enable White-Label on Checkout**:
```python
# In billing service
if new_plan_type == PlanType.AGENCY:
    await db.organizations.update_one(
        {"_id": ObjectId(organization_id)},
        {
            "$set": {
                "white_label_enabled": True,
                "updated_at": datetime.utcnow()
            }
        }
    )
```

**Disable White-Label on Downgrade**:
```python
# When downgrading from AGENCY to lower tier
if old_plan == PlanType.AGENCY and new_plan != PlanType.AGENCY:
    await db.organizations.update_one(
        {"_id": ObjectId(organization_id)},
        {
            "$set": {
                "white_label_enabled": False,
                "branding": None,
                "custom_domain": None,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    # Send notification email
    await email_service.send_white_label_disabled_email(...)
```

## Testing

### Unit Tests

```python
# tests/test_white_label.py

async def test_create_client_without_agency_tier():
    """Test that client creation requires AGENCY tier"""
    # Setup: Organization on BUSINESS tier
    org = await create_test_organization(plan="BUSINESS")
    
    # Attempt to create client
    response = await client.post(
        f"/api/v1/white-label/organizations/{org.id}/clients",
        json={"name": "Test Client"},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "WHITE_LABEL_NOT_ENABLED"

async def test_custom_domain_uniqueness():
    """Test that custom domains are unique across organizations"""
    # Setup: Two organizations
    org1 = await create_test_organization()
    org2 = await create_test_organization()
    
    # Org1 sets domain
    await client.put(
        f"/api/v1/white-label/organizations/{org1.id}/custom-domain",
        json={"domain": "content.agency1.com"},
        headers={"Authorization": f"Bearer {token1}"}
    )
    
    # Org2 tries to use same domain
    response = await client.put(
        f"/api/v1/white-label/organizations/{org2.id}/custom-domain",
        json={"domain": "content.agency1.com"},
        headers={"Authorization": f"Bearer {token2}"}
    )
    
    assert response.status_code == 409
    assert "already in use" in response.json()["detail"]

async def test_client_quota_enforcement():
    """Test that client quota is enforced"""
    # Setup: Client with 10 post quota
    client = await create_test_client(posts_quota=10, posts_used=9)
    
    # Generate 1 more post (should succeed)
    response = await generate_post(client_id=client.id)
    assert response.status_code == 201
    
    # Try to generate another post (should fail)
    response = await generate_post(client_id=client.id)
    assert response.status_code == 429
    assert "quota exceeded" in response.json()["detail"]
```

### Manual Testing

```bash
# 1. Enable white-label for organization
curl -X PUT http://localhost:8000/api/v1/white-label/organizations/{org_id}/branding \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "logo_url": "https://via.placeholder.com/200x50",
    "primary_color": "#2563eb",
    "secondary_color": "#1e40af"
  }'

# 2. Set custom domain
curl -X PUT http://localhost:8000/api/v1/white-label/organizations/{org_id}/custom-domain \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"domain": "content.testcampaign.com"}'

# 3. Create client
curl -X POST http://localhost:8000/api/v1/white-label/organizations/{org_id}/clients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Client",
    "posts_quota": 25
  }'

# 4. List clients
curl http://localhost:8000/api/v1/white-label/organizations/{org_id}/clients \
  -H "Authorization: Bearer $TOKEN"
```

## ROI & Business Impact

### Pricing Strategy
- **Base Price**: R2,999/month (BUSINESS tier)
- **Agency Price**: R4,499/month (50% markup)
- **Additional Revenue**: R1,500/month per agency customer

### Target Market
- **Total Addressable Market**: 150,000+ marketing agencies globally
- **Serviceable Market**: 5,000 agencies managing 5-20 clients each
- **Initial Target**: 50-100 agencies in Year 1

### Revenue Projections
**Year 1 (50 agency customers)**:
- Monthly Revenue: 50 × R4,499 = R224,950/month
- Annual Revenue: R2.7M (~$135k USD)

**Year 2 (200 agency customers)**:
- Monthly Revenue: 200 × R4,499 = R899,800/month
- Annual Revenue: R10.8M (~$540k USD)

### Cost Structure
**Development** (Phase 5):
- Engineering: R600k-R900k (2 months, 1 FTE)
- Design: R75k-R150k (white-label UI)
- Infrastructure: R15k-R30k/month (multi-tenant isolation)
- **Total**: R690k-R1.08M one-time + R180k-R360k/year

**ROI**:
- **Break-even**: 23-36 customers (4-6 months)
- **Year 1 ROI**: 150-250%
- **Payback Period**: 4-6 months

## Next Steps

### Immediate (Post-Deployment)
1. **Create MongoDB indexes** (see above)
2. **Test all endpoints** with Postman/curl
3. **Frontend integration**: Branding preview, client management UI
4. **Documentation**: Help center articles for agencies

### Short-Term (1-2 Months)
1. **Email templates**: Welcome emails for new clients
2. **Client onboarding**: Guided setup for first client
3. **Usage reports**: Per-client analytics dashboard
4. **Billing reports**: Invoice breakdown by client

### Medium-Term (3-6 Months)
1. **Client portal**: Separate login for end clients (view their content only)
2. **Multi-brand support**: Agencies with multiple brands
3. **Reseller program**: Volume discounts for 50+ clients
4. **White-label WordPress plugin**: Branded plugin for client sites

## Support & Troubleshooting

### Common Issues

**Q: Client creation fails with "WHITE_LABEL_NOT_ENABLED"**
A: Organization must be on AGENCY tier. Upgrade via `/api/v1/billing/checkout`.

**Q: Custom domain not working after 48 hours**
A: Check DNS propagation with `dig content.agency.com`. Verify CNAME points to `app.serelo.com`.

**Q: Branding not applying in UI**
A: Ensure `white_label_enabled: true` in organization. Check browser console for CSS errors.

**Q: Client quota not enforcing**
A: Verify `posts_quota` is set (not null). Check `posts_used` is incrementing correctly.

### Debug Commands

```python
# Check organization white-label status
org = await db.organizations.find_one({"_id": ObjectId(org_id)})
print(f"White-label enabled: {org.get('white_label_enabled')}")
print(f"Branding: {org.get('branding')}")
print(f"Custom domain: {org.get('custom_domain')}")

# Check client quota usage
client = await db.clients.find_one({"_id": ObjectId(client_id)})
print(f"Quota: {client['posts_quota']}, Used: {client['posts_used']}")

# List all clients for organization
clients = await db.clients.find({"organization_id": ObjectId(org_id)}).to_list(None)
print(f"Total clients: {len(clients)}")
for c in clients:
    print(f"  - {c['name']}: {c['posts_used']}/{c['posts_quota']} posts")
```

## Conclusion

Phase 5 provides a complete white-label solution that enables agencies to:
- ✅ Brand the platform as their own
- ✅ Manage multiple client workspaces
- ✅ Control usage and quotas per client
- ✅ Charge clients under their brand
- ✅ Offer white-label as a premium tier

This positions Serelo as a B2B2C platform, unlocking the agency market with higher ARPU (+50%) and lower churn rates (agencies are stickier than individual users).

**Investment**: R690k-R1.08M  
**Payback**: 4-6 months  
**Year 1 Revenue Potential**: R2.7M (~$135k USD)
