"""Bounded health observation for an explicitly selected local endpoint.

A healthy HTTP response is not authentication, model attestation or proof
of inference. No user content, no external network, no retries.
"""
import http.client
from .adapter import LocalModel, strict_json


def health_report(port):
    LocalModel(port)
    result={'endpoint':'127.0.0.1','port':port,'status':'UNAVAILABLE',
            'model_identity':'NOT_VERIFIED','inference':'NOT_RUN'}
    conn=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
    try:
        conn.request('GET','/health',headers={'Accept-Encoding':'identity'})
        response=conn.getresponse()
        if response.status!=200:
            return {**result,'reason':'HTTP_STATUS'}
        if response.getheader('Content-Encoding','identity').lower()!='identity':
            return {**result,'reason':'ENCODING'}
        raw=response.read(4097)
        if len(raw)>4096:
            return {**result,'reason':'RESPONSE_SIZE'}
        doc=strict_json(raw)
        if type(doc) is not dict or doc.get('status')!='ok':
            return {**result,'reason':'NOT_READY'}
        return {**result,'status':'READY_REPORTED','reason':None}
    except (OSError,http.client.HTTPException,ValueError):
        return {**result,'reason':'HEALTH_FAILED'}
    finally:
        conn.close()
