# webhook/app.py
from flask import Flask, request, jsonify
import json


app = Flask(__name__)


# Simple validation rule: deny if metadata.labels contains admission.example.com/deny == "true"


@app.route('/validate', methods=['POST'])
def validate():
    try:
        req = request.get_json()
    except Exception:
        return jsonify({}), 400

    # AdmissionReview request has `request` field
    adm_request = req.get('request')
    uid = None
    if adm_request:
        uid = adm_request.get('uid')
        obj = adm_request.get('object', {})
    else:
        # malformed admission request')
        return admission_response(uid, allowed=False, message='malformed admission request')
    
    # extract labels
    metadata = obj.get('metadata', {})
    labels = metadata.get('labels', {}) or {}
    deny_value = labels.get('admission.example.com/deny')
    if deny_value and str(deny_value).lower() in ('true', '1', 'yes'):
        return admission_response(uid, allowed=False, message='Pod creation denied by admission webhook (label set)')
    return admission_response(uid, allowed=True)




def admission_response(uid, allowed, message=None):
# Follow Kubernetes AdmissionReview V1 structure
    resp = {
    'apiVersion': 'admission.k8s.io/v1',
    'kind': 'AdmissionReview',
    'response': {
    'uid': uid,
    'allowed': bool(allowed),
    }
    }
    if message:
        resp['response']['status'] = {
        'message': message
        }
    return jsonify(resp)




if __name__ == '__main__':
    # listen on 0.0.0.0:443; TLS termination handled by Kubernetes mounting a tls Secret
    app.run(host='0.0.0.0', port=443, ssl_context=('/certs/tls.crt', '/certs/tls.key'))