# NetQ credential preflight for Topograph

This is a small, separate Helm chart that performs a real NetQ login before the
official Topograph chart is installed or upgraded. It does **not** modify or
wrap NVIDIA's chart. Run it successfully first, then install/upgrade Topograph.
A separate release cannot automatically block another Helm release.

## 1. Create the Secret

Keep the file out of Git. The validator intentionally accepts JSON syntax,
which is a valid YAML document and handles escaped characters safely:

```sh
umask 077
cat > credentials.yaml <<'EOF'
{"username":"REPLACE_WITH_NETQ_USER","password":"REPLACE_WITH_NETQ_PASSWORD"}
EOF

kubectl create namespace topograph --dry-run=client -o yaml | kubectl apply -f -
kubectl create secret generic netq-creds -n topograph \
  --from-file=credentials.yaml=./credentials.yaml \
  --dry-run=client -o yaml | kubectl apply -f -
rm -f credentials.yaml
```

Do not put credentials in values files, command-line arguments, CI logs, or Git.

## 2. Configure the preflight chart

Copy the example and set the actual NetQ base URL and login path for the
deployed NetQ release. The default login path is a configurable assumption,
not a guarantee across NetQ versions.

```sh
helm upgrade --install netq-preflight ./deploy/netq-preflight \
  --namespace topograph --create-namespace \
  --set-string provider.params.apiUrl=https://netq.example.com \
  --set-string provider.params.loginPath=/api/netq/auth/v1/login
```

The Secret must exist before this command. The hook fails the preflight release
if login fails. The validator checks HTTP 200 and a JSON `access_token` or
`token` field. Confirm the endpoint and response schema against the target
NetQ version before production use.

For a private CA, mount the CA bundle into the validator container and set
`provider.params.caCertPath` to its in-container path. The chart does not
disable TLS verification. Do not use `insecureSkipVerify`.

## 3. Install the official Topograph chart

Only after the preflight release succeeds:

```sh
helm repo add topograph https://helm.ngc.nvidia.com/nvidia/topograph
helm repo update
helm upgrade --install topograph topograph/topograph \
  --namespace topograph \
  -f values-netq.yaml
```

The Topograph values file must use the chart-version-specific schema, including
`provider.name: netq` and `config.credentialsSecret: netq-creds` where those
keys are supported. Verify with `helm show values topograph/topograph` and
`helm template` for the exact chart version.

## 4. Validate and rotate

Run the preflight release again after rotating the Secret. Restart the
Topograph workload according to the official chart's rollout procedure so it
reloads the mounted credential file. A successful preflight proves only that
the configured login endpoint accepted the credentials at that time; it does
not prove topology generation or live NVIDIA integration.

## Security notes

- The validator never prints credentials or the authentication response.
- The Secret is mounted read-only.
- The default Python SSL trust store is used; a CA bundle can be configured.
- Use a pinned, internally scanned validator image in production rather than
  the floating example tag.
- Restrict Secret RBAC and enable Kubernetes audit controls.
