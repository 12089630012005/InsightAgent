"""Return validated JSON text or a safe error label. Never log prompts or keys."""
import os
import httpx

DEFAULT_MODEL = 'openai/gpt-oss-20b'

class GroqError(Exception):
    pass

def complete(system, question):
    key = os.getenv('GROQ_API_KEY', '').strip()
    model = os.getenv('GROQ_MODEL', '').strip() or DEFAULT_MODEL
    if not key or not key.isascii() or any(not ch.isprintable() or ch.isspace() for ch in key):
        raise GroqError('check API key formatting')
    payload = dict(model=model, temperature=0, response_format={'type':'json_object'},
                   messages=[{'role':'system','content':system},{'role':'user','content':question}])
    if model.startswith('openai/gpt-oss-'):
        payload['reasoning_effort']='low'
    try:
        response = httpx.post('https://api.groq.com/openai/v1/chat/completions',
                              headers={'Authorization':'Bearer '+key},json=payload,timeout=20)
        response.raise_for_status()
        return response.json()['choices'][0]['message']['content']
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        reason = {400:'invalid request or model',401:'API key rejected',403:'access denied',
                  404:'model unavailable',429:'rate limit reached'}.get(status,'provider error')
        raise GroqError(f'HTTP {status} {reason}') from None
    except httpx.TimeoutException:
        raise GroqError('timeout') from None
    except httpx.RequestError:
        raise GroqError('connection failure') from None
    except (ValueError,KeyError,IndexError,TypeError):
        raise GroqError('invalid response') from None
