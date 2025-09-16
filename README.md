This repo is a learning exercise to create a simple validating admissions webhook in python. The webhook runs as a deployment inside the k8s cluster itself and validates if the pod being created has a particular label set. If it is set , the validation fails and the pod creation is not allowed by K8s.

# Create TLS certificates, keys
K8s communicates with the admission webhook via HTTPS only. This requires creating the TLS certificates and keys. The code is as below:

```bash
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
```

Points to note:
-  `CN=webhook-svc.admission-demo.svc`. => When you create your own, remember to set the service name to webhook-svc and namespace to admission-demo

# Create a TLS Secret
```bash
kubectl create secret tls webhook-tls --cert=server.crt --key=server.key -n admission-demo
```
- `server.crt` and `server.key` are created in the step "Create tls certificates, keys"
- The TLS secret will be mounted to the webhook pod in a later section. The code can then use the secret and certificate to serve HTTPS traffic

# Implement Validating admission webhook
Refer to k8s documentation to understand the request and response JSON payload. The request JSON sent to validating admission webhook needs to be processed accordingly.
The code is in `validating-webhook.py`

To test locally before deploying to k8s:
```bash
        curl -k \
          -X POST \
          -H "Content-Type: application/json" \
          --data '{
            "apiVersion": "admission.k8s.io/v1",
            "kind": "AdmissionReview",
            "request": {
              "uid": "1234",
              "kind": {"group":"", "version":"v1", "kind":"Pod"},
              "resource": {"group":"", "version":"v1", "resource":"pods"},
              "namespace": "default",
              "operation": "CREATE",
              "object": {
                "apiVersion":"v1",
                "kind":"Pod",
                "metadata":{"name":"test-pod"},
                "spec":{"containers":[{"name":"nginx","image":"nginx"}]}
              }
            }
          }' \
          https://localhost:443/validate 
        
{"apiVersion":"admission.k8s.io/v1","kind":"AdmissionReview","response":{"allowed":true,"uid":"1234"}}
```
# Build and push docker image
The above python code needs to be packaged in a Docker image and pushed to any container registry. 
```bash
docker build -t validating-webhook:latest .
```

## Using OCI OCIR
This section describes the steps to use OCI OCIR as a container registry
- `oci session authenticate`
- `secret=$(oci raw-request --http-method GET --target-uri https://iad.ocir.io/20180419/docker/token --auth security_token --profile <profile> | jq -r '.data.token')`
- `docker login phx.ocir.io -u BEARER_TOKEN -p "$secret"`
- `docker tag validating-webhook ord.ocir.io/<tenancy_namespace>/<repository>:<tag?>`
- `docker push ord.ocir.io/<tenancy_namespace>/<repository>:<tag?>`

# Deploy using deployment and service
We will now create a deployment which runs the webhook and a service so it can be accessed by k8s api server

## Deployment
- Deployment YAML is implemented in `validating-webhook-deployment.yaml`
- Point the image to the location where the docker image is pushed to
- Mount the TLS secret as shown above. This makes the tls.crt and tls.key available inside the pod at : /certs/tls.crt and /certs/tls.key
- Make sure the deployment is created in `admission-demo` namespace. This ensures the CN is correct

## Service
- Service YAML is implemented in `validating-webhook-service.yaml`
- Make sure the service name matches the name specified in the CN of the cert in step: "Create TLS certificates, keys"
- Make sure the service is created in `admission-demo` namespace. This ensures the CN is correct

# Configure the webhook with k8s
- Configuration YAML is implemented in `validating-webhook-configuration.yaml`
- Register the webhook with k8s. so that the API Server can invoke the webhook when a pod is created. It should call `webhook-svc` service in `admission-demo` namespace.

# See it in action
Lets now create a pod and see it being denied.
- Run: `kubectl apply -f sample-pod-denied.yaml`
- This should throw an error: `Error from server: error when creating "sample-pod-denied.yaml": admission webhook "deny-pod-label.admission.example.com" denied the request: Pod creation denied by admission webhook (label set)`



