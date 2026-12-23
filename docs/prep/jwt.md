# JWT

JWT stands for JSON Web Token. Kairos issues one after a successful
login. It is a string with three parts separated by dots.

```text
header.payload.signature

header     -> Which algorithm was used, such as HS256
payload    -> Claims, such as the account ID and expiry time
signature  -> Lets the server check who signed the token and
              whether the header or payload changed
```

Anyone holding this kind of JWT can read its header and payload.
The signature protects them against undetected changes. Keep
passwords out of JWT claims and keep the token itself private.

## What Kairos does at login

```text
Check email and password
    |
    v
Sign a JWT with the server's secret key
    |
    +--> Store a SHA-256 hash of the whole token in PostgreSQL
    |
    +--> Send the original token in an HttpOnly cookie
```

The token includes the account ID (sub), expiry (exp), issuer (iss),
audience (aud), issue time (iat), and a unique token ID (jti).
The browser can send the cookie with requests. HttpOnly prevents
page JavaScript from reading the cookie.

## What Kairos does at logout

```text
Check request origin
    |
    v
Hash the cookie value, if present
    |
    v
Delete the matching session row, if present
    |
    v
Return 204 and tell the browser to clear the cookie
```

Logout uses the hash of the full cookie value. It does not decode
the JWT or check its signature or expiry. The hash identifies the
exact session row to revoke.

## Signature vs session record

The JWT signature answers: Did a holder of the signing key issue
this token with these claims?

The session record answers: Does Kairos still have this session?
Logout deletes the record. A protected endpoint using this design
would need to validate the signature and claims, including expiry,
and check that the matching session is still active. The current
Kairos routes issue and revoke sessions. The protected-endpoint
checks describe how a future route would use them.

## Quick recall

The signature protects the token's claims. The stored SHA-256 hash
identifies the session row. The cookie carries the token.

See server/src/kairos/auth/service.py and
server/src/kairos/api/routes/sessions.py.
