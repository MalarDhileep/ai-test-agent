# Shop platform runbook

## Services
- auth: login, tokens. Uses database orders-db.
- cart: shopping cart and session cache. Runs on Kubernetes, pod memory limit 2 GB.
- payment: talks to the payment gateway razorpay-gw. Retries a failed call 3 times.
- catalog: product pages and search.

## DB connection timeouts (orders-db)
Symptom: "DB connection timeout after 5000ms" and pool_active=50/50.
Cause: the connection pool is exhausted, usually by slow queries or a traffic spike.
Fix: check slow query log, raise pool size to 80 as a stopgap, page the DBA on-call.

## Payment gateway 502 errors
Symptom: status=502 Bad Gateway from razorpay-gw.
Cause: the gateway is down or overloaded. This is outside our code.
Fix: check the gateway status page, switch to backup gateway paytm-gw if errors last over 5 minutes,
and tell support so customers are not charged twice.

## Memory leak / OutOfMemoryError in cart
Symptom: JVM heap usage keeps rising after GC, then java.lang.OutOfMemoryError and OOMKilled restarts.
Cause: objects that are never released, for example an unbounded session cache.
Fix: take a heap dump before restart, cap the session cache (max 10,000 entries, 30 min TTL).

## Escalation
On-call engineer first, then the team lead. Severity 1 = payments failing for more than 5 minutes.
