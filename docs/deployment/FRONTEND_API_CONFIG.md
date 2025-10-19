# Frontend API Configuration - New Credential Required

## 🆕 New Credential Added

We've added frontend environment variable configuration to ensure the React app can communicate with the backend API.

### Credential to Add in Jenkins

**Credential ID:** `SERELO_VITE_API_URL`  
**Type:** Secret text  
**Value:** `https://api.serelo.artemisinnovations.co.za`  

⚠️ **Important:** 
- Use the **full public URL** (https://api.serelo.artemisinnovations.co.za)
- Do NOT use internal Docker URLs (http://serelo-api:8000)
- This is baked into the frontend build, not runtime configurable

### Also Reusing Existing Credential

**Credential ID:** `SERELO_PAYSTACK_PUBLIC`  
**Purpose:** Already used by backend, now also passed to frontend for checkout

## What Changed

### 1. Frontend Dockerfile
```dockerfile
# Build arguments for frontend config
ARG VITE_API_URL
ARG VITE_PAYSTACK_PUBLIC_KEY

# Set as environment variables during build
ENV VITE_API_URL=${VITE_API_URL}
ENV VITE_PAYSTACK_PUBLIC_KEY=${VITE_PAYSTACK_PUBLIC_KEY}
```

### 2. Jenkinsfile.web.prod
```groovy
stage('Docker Build') {
    steps {
        withCredentials([
            string(credentialsId: 'SERELO_VITE_API_URL', variable: 'VITE_API_URL'),
            string(credentialsId: 'SERELO_PAYSTACK_PUBLIC', variable: 'VITE_PAYSTACK_PUBLIC_KEY')
        ]) {
            // Pass as build args to Docker
            docker build \
                --build-arg VITE_API_URL="${VITE_API_URL}" \
                --build-arg VITE_PAYSTACK_PUBLIC_KEY="${VITE_PAYSTACK_PUBLIC_KEY}" \
                ...
        }
    }
}
```

## Why This Approach?

**Vite bundles environment variables at build time**, not runtime. The API URL gets hardcoded into the compiled JavaScript bundle.

### Alternative Approaches (Not Used)
❌ Runtime env injection - Doesn't work with Vite's build process  
❌ Window globals - Requires custom script injection  
❌ Config files - Need to be baked in at build time anyway  

✅ **Build-time arguments** - Clean, standard Vite approach

## Testing After Deployment

Once deployed, check the browser console:
```javascript
// Frontend will use this URL for all API calls
console.log(import.meta.env.VITE_API_URL)
// Should show: https://api.serelo.artemisinnovations.co.za
```

## Credential Update Checklist

- [ ] Add `SERELO_VITE_API_URL` in Jenkins with value: `https://api.serelo.artemisinnovations.co.za`
- [ ] Verify `SERELO_PAYSTACK_PUBLIC` already exists in Jenkins
- [ ] Commit and push changes
- [ ] Re-run Web pipeline to build with new configuration
- [ ] Test frontend can reach API after deployment

## URLs Summary

| Environment | API URL |
|-------------|---------|
| **Development** | `http://localhost:8000` |
| **Production** | `https://api.serelo.artemisinnovations.co.za` |

Frontend will be accessible at: `https://app.serelo.artemisinnovations.co.za`
