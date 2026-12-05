// keycloak-js check-sso: hand the redirect URL back to the app (external file for the CSP)
parent.postMessage(location.href, location.origin)
