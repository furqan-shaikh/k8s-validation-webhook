# 1) create CA private key and cert
openssl genrsa -out ca.key 2048
openssl req -x509 -new -nodes -key ca.key -subj "/CN=admission-demo-ca" -days 3650 -out ca.crt


# 2) create server key and CSR
openssl genrsa -out server.key 2048
openssl req -new -key server.key -subj "/CN=webhook-svc.admission-demo.svc" -out server.csr


# 3) Create extfile for SAN (service name). Adjust DNS names to match Service name and namespace
cat > extfile.cnf <<EOF
subjectAltName = DNS:webhook-svc, DNS:webhook-svc.admission-demo, DNS:webhook-svc.admission-demo.svc
EOF


# 4) sign server cert with CA
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 365 -extfile extfile.cnf

# 5) capture CA bundle (base64) to embed into ValidatingWebhookConfiguration
cat ca.crt | base64 | tr -d "\n" > ca_bundle_base64.txt
