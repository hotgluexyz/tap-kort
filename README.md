# tap-kort

A [Singer](https://www.singer.io/) tap for KORT/Payfirma transactions, built with
[hotglue-singer-sdk](https://github.com/hotgluexyz/HotglueSingerSDK).

## v1 Scope

- OAuth `client_credentials` authentication against Payfirma auth service.
- One stream: `transactions`.
- Incremental sync using replication key `date` (derived from `transaction_time`).
- Normalized output fields for KORT compatibility.

## API Notes

- Auth endpoint: `https://auth.payfirma.com/oauth/token`
- Transaction service base URL:
  `https://apigateway.payfirma.com/transaction-service`
- Transactions endpoint path: `GET /transaction`
- When `isSandbox=true`, Payfirma hosts are rewritten to `sandbox-*`
  (for example `auth.payfirma.com` -> `sandbox-auth.payfirma.com`).

## Configuration

| Setting | Type | Required | Default | Description |
| ------- | ---- | -------- | ------- | ----------- |
| `client_id` | string | yes | - | Payfirma OAuth client ID. |
| `client_secret` | string | yes | - | Payfirma OAuth client secret. |
| `isSandbox` | boolean | no | `false` | If true, use sandbox Payfirma hosts. |
| `start_date` | string (datetime) | no | `2020-01-01T00:00:00Z` | Earliest transaction date to sync. |
| `page_size` | integer | no | `200` | Request size passed as `limit` query param. |
| `api_base_url` | string | no | Payfirma default | Optional API base override. |
| `auth_endpoint` | string | no | Payfirma default | Optional OAuth endpoint override. |

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

```bash
tap-kort --config config.json --discover > catalog.json
tap-kort --config config.json --catalog catalog.json --state state.json > data.singer
```

## Output Field Mapping

The `transactions` stream keeps selected Payfirma fields and exposes normalized fields:

- `transaction_id`: from `transaction_id` (fallback: `id`, always emitted as string)
- `amount`: from `amount`
- `date`: derived from `transaction_time` (unix milliseconds) as ISO-8601 UTC
- `method`: from `card_type` (fallback: `transaction_type`)
- `transaction_status`: from `transaction_status` (fallback: `transaction_result`)

Current stream schema:

- `transaction_id` (string, primary key)
- `amount` (number)
- `date` (datetime, replication key)
- `method` (string)
- `transaction_time` (integer, milliseconds)
- `transaction_type` (string)
- `transaction_status` (string)
- `transaction_success` (boolean)
- `card_type` (string)
- `channel` (string)
- `id` (integer)

## Response Parsing Behavior

The base stream parser accepts multiple known list shapes from Payfirma responses:

- Top-level array response
- Object response with one of:
  - `entities`
  - `transactions`
  - `data`
  - `result`

Pagination behavior:

- Requests include `limit` (`page_size`) and optional `after`.
- Incremental filtering sends `from_date` from configured/state-derived start timestamp.

## Error Handling

- Auth `4xx` errors are treated as customer credential/config errors.
- Auth `5xx` errors are treated as retriable infrastructure errors.
- Non-auth API `4xx` errors are treated as fatal API errors.
- Non-auth API `5xx` errors are treated as retriable API errors.

## Token Persistence Behavior

After successful auth, the tap stores refreshed `access_token` and `expires_in`
back into the active config file (when a config file path is provided).

