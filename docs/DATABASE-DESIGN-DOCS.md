# PostgreSQL Database Schema
```sql
CREATE TABLE IF NOT EXISTS hubspot_deals.hubspot_deals (
    id VARCHAR(64) PRIMARY KEY, dealname VARCHAR(255), amount NUMERIC(15,2),
    dealstage VARCHAR(100), pipeline VARCHAR(100), closedate TIMESTAMPTZ,
    dealtype VARCHAR(100), description TEXT, hubspot_owner_id VARCHAR(64),
    createdate TIMESTAMPTZ, hs_lastmodifieddate TIMESTAMPTZ, archived BOOLEAN,
    raw_properties JSONB, _extracted_at TIMESTAMPTZ NOT NULL,
    _scan_id VARCHAR(255) NOT NULL, _tenant_id VARCHAR(255) NOT NULL
);
CREATE INDEX idx_deals_tenant_scan ON hubspot_deals.hubspot_deals (_tenant_id, _scan_id);
CREATE INDEX idx_deals_stage ON hubspot_deals.hubspot_deals (dealstage);
```
