
# Food Menu & Feedback Agent - Adoption Kit

## Day 17: Multi-Client Adoption

This adoption kit allows different PG hostels and mess businesses
to configure the Food Menu & Feedback Agent without maintaining
separate application codebases.

## 1. Requirements

- Python 3.11+
- Project dependencies from requirements.txt
- MySQL configured where database features are required
- Groq API credentials where online LLM access is required
- Client-specific configuration file

## 2. Client Configuration

Client settings are stored in the config directory.

| File | Client |
|---|---|
| config/client.yaml | Demo PG, Hyderabad |
| config/client_b.yaml | Sunrise Student Hostel, Bengaluru |

Each configuration supports:

- Client identity and business type
- City, language and timezone
- Contact hours and currency
- Assistant branding and welcome message
- Feature flags
- Human approval requirements

## 3. Onboarding a New Client

1. Copy an existing client YAML configuration.
2. Assign a unique client_id.
3. Update the business name, city and contact details.
4. Configure the assistant branding.
5. Enable or disable supported features.
6. Preserve mandatory approval actions.
7. Prepare the client's data using DATA_SCHEMA.md.
8. Configure the client's database and credentials securely.
9. Test the configuration before deployment.

## 4. Loading a Client

The configuration loader is located at:

app/client_config.py

Example:

```python
from app.client_config import get_active_client

client = get_active_client("config/client.yaml")

print(client["client_name"])
print(client["branding"]["assistant_name"])
```

To load the second client:

```python
client = get_active_client("config/client_b.yaml")
```

The same loader supports both configurations.

## 5. Client Swap Test

Run:

```cmd
pytest -v tests/test_client_adoption.py
```

The tests verify:

- Both client configurations load successfully.
- Client identities and locations differ.
- Branding is independent.
- Feature settings are independent.
- Mandatory approval requirements are preserved.
- Invalid configurations are rejected.

## 6. Human Approval and Security

The application currently protects these actions:

- send_message
- submit_feedback
- simulate_payment
- schedule_event

These actions require human approval in the existing LangGraph workflow.

Client configuration must never be used to bypass application-level
approval or authorization checks.

## 7. Data Isolation

Each business must use its own authorized data source and credentials.

Do not share resident records, feedback, payment information,
or private documents between clients.

The configuration flag `isolated_per_client` documents the
intended isolation requirement. It does not itself implement
database-level tenant isolation.

## 8. Deployment

Before onboarding a production client:

1. Configure environment variables securely.
2. Provision a separate database or enforce tenant isolation.
3. Validate access permissions.
4. Configure the required communication channel.
5. Test API and agent functionality.
6. Obtain client approval before production rollout.

Docker deployment can be used where the project's Docker
configuration is available.

## 9. Adoption Test Results

Run the client adoption tests and the complete regression suite
before accepting a new client.

The client configuration loader demonstrates configuration
switching. Production runtime integration, tenant-level database
isolation and channel provisioning must be completed and verified
before claiming full multi-tenant production support.

---

**Project:** PG Food Menu & Feedback Agent

**Milestone:** Day 17 - Client Adoption

**Deliverables:** Client configuration, adoption guide and client swap tests.
