# API Troubleshooting Guide

## 401 Unauthorized Error
A 401 error means your API key is invalid or expired. Steps to fix:
1. Go to your dashboard and regenerate your API key
2. Pass the key in the Authorization header as: Bearer YOUR_KEY
3. Check that the key has the correct permissions enabled
4. Ensure the key is not expired (keys expire after 90 days by default)

## 429 Rate Limit Exceeded
You have exceeded the allowed number of API requests per minute.
- Free plan: 60 requests/minute
- Pro plan: 1000 requests/minute
- Solution: Implement exponential backoff retry logic
- Contact support to upgrade your plan for higher limits

## 500 Internal Server Error
This is a server-side issue. Steps:
1. Check our status page at status.example.com
2. Retry after 5 minutes
3. If persistent, share your request ID with support team

## API Authentication Setup
To authenticate API calls, include the following header in every request:
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json

## Common API Error Codes
- 400 Bad Request: Malformed request body or missing required fields
- 403 Forbidden: API key does not have permission for this endpoint
- 404 Not Found: Endpoint URL is incorrect
- 503 Service Unavailable: Server is temporarily down, retry later
