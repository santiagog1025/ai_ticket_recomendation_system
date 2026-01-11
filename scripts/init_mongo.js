// MongoDB initialization script
// Creates database and collections with indexes

db = db.getSiblingDB('ai_ticket_audit');

// Create collections
db.createCollection('audit_events');

// Create indexes for audit_events collection
db.audit_events.createIndex({ "timestamp": -1 });
db.audit_events.createIndex({ "event_type": 1 });
db.audit_events.createIndex({ "resource_id": 1 });
db.audit_events.createIndex({ "resource_id": 1, "resource_type": 1 });
db.audit_events.createIndex({ "trace_id": 1 });
db.audit_events.createIndex({ "severity": 1 });
db.audit_events.createIndex({ "status": 1 });
db.audit_events.createIndex({ "timestamp": -1, "severity": 1 });

// Optional: Create TTL index for automatic cleanup (90 days)
// Uncomment to enable automatic deletion of old audit events
// db.audit_events.createIndex(
//     { "timestamp": 1 },
//     { expireAfterSeconds: 7776000 }  // 90 days
// );

print('MongoDB initialized successfully');
print('Database: ai_ticket_audit');
print('Collections and indexes created');
