# HubSpot Deals API Integration
- **Endpoint:** `GET https://api.hubapi.com/crm/v3/objects/deals`
- **Auth:** `Authorization: Bearer <HUBSPOT_ACCESS_TOKEN>` (Scope: `crm.objects.deals.read`)
- **Params:** `limit` (max 100), `after` (cursor), `properties` (`dealname,amount,dealstage,pipeline,closedate,dealtype,description,createdate,hs_lastmodifieddate,hubspot_owner_id`), `archived` (`false`)
- **Rate Limit:** 150 requests / 10 seconds (`429` handled with `Retry-After` backoff).
