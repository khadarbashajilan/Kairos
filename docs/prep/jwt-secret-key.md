# JWT secret key

Kairos reads its signing key from AUTH_JWT_SIGNING_KEY. It is 32 random
bytes stored as 64 hexadecimal characters in the server's configuration.
Kairos converts the hex back to bytes before using the key.

## How login creates the signature

```text
Encoded header.payload  ----+
                             +--> HMAC-SHA256 --> Encoded signature
Server secret key       -----+

JWT sent in the browser cookie: header.payload.signature
```

The header describes the token and includes its signing algorithm.
The payload holds claims such as the account ID and expiry. HS256 is
the JWT name for HMAC-SHA256, which uses the secret key and the
encoded header and payload to calculate the signature.

## How the server would check it

```text
Read header.payload from the received JWT
    |
    v
Calculate the expected signature with the server's key
    |
    v
Compare it with the signature in the JWT
    |
    +--> Different? Reject the token.
    |
    +--> Match? Continue with claim and active-session checks.
```

If someone edits the account ID in the payload, the server calculates
a different expected signature. Kairos signs JWTs at login today.
The verification flow above describes a future protected route.

## Where each value lives

```text
Server configuration  -> Secret key
Browser cookie        -> Whole JWT, including its signature
PostgreSQL            -> SHA-256 hash of the whole JWT
```

Logout hashes the cookie value and deletes the matching session row.
The password reset flow uses the same server key to sign and verify a
separate reset token.

## Quick recall

- The secret key stays on the server.
- The signature travels with the JWT.
- The stored hash identifies the session row.

See server/src/kairos/config.py, auth/service.py, api/routes/sessions.py,
and auth/password_reset.py. The auth files are under server/src/kairos/.
