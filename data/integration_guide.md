# Integration Guide

## Webhook Setup
Webhooks send real-time notifications to your system when events occur.
Setup steps:
1. Go to Dashboard > Settings > Webhooks
2. Enter your endpoint URL (must be HTTPS for security)
3. Select the events you want to subscribe to
4. Click Save and use the Test button to verify delivery

## Database Integration
Supported databases: PostgreSQL, MySQL, MongoDB, SQLite
Standard connection string format:
postgresql://username:password@host:port/database_name

Common database connection issues:
- Firewall blocking port: Whitelist our IP range 203.0.113.0/24
- SSL required: Add ?sslmode=require to your connection string
- Timeout errors: Increase connection pool size in your settings

## Third-Party Platform Integrations
- Slack: Available on all paid plans via Dashboard > Integrations > Slack
- Zapier: Available on Pro plan and above, supports 3000+ apps
- Salesforce: Enterprise plan only, contact sales for setup
- Google Sheets: Available on all paid plans for data export and sync

## SDK Installation Commands
Python: pip install example-sdk
Node.js: npm install example-sdk
PHP: composer require example/sdk
Ruby: gem install example-sdk
Java: Add Maven dependency from docs.example.com/java

## API Rate Limits by Plan
Free: 100 API calls per day
Starter: 10,000 API calls per day
Pro: 100,000 API calls per day
Enterprise: Unlimited API calls
