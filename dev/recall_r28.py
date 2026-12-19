"""Run explicitly with python -B -m dev.recall_r28 on the verified target.

Exercises real model turns with supplied transcripts. Never opens audio devices.
"""
from ruiki.desktop import BASELINE, owned_model
from ruiki.product_runtime import ProductRuntime


def evaluate():
    cases = [
        ('My test code is LIME47. Say OK.', 'What is my test code?', 'LIME47'),
        ('My project nickname is Cedar27.', 'What is my project nickname? Give only the value.', 'Cedar27'),
        ('Tên dự án của tôi là Mây Xanh.', 'Tên dự án của tôi là gì?', 'Mây Xanh'),
        ('Mã mẫu thử là TRUC92.', 'Mã mẫu thử là gì?', 'TRUC92'),
        ('The folder label is Elm21.', 'What is the folder label?', 'Elm21'),
        ('My project name is North4.', 'Correction: the project is South9. What is its current name?', 'South9'),
        ('My test code is LIME47. Say OK.', 'Repeat the test code I gave you in my previous message.', 'LIME47'),
        ('My project nickname is Cedar27.', 'What is my project nickname?', None),
        ('Mã đơn hàng là SEN83.', 'Cho tôi biết mã đơn hàng.', 'SEN83'),
        ('We named our mockup Orbit61.', 'What did we name our mockup?', 'Orbit61'),
    ]
    failed = []
    for index, (initial, question, expected) in enumerate(cases):
        runtime = ProductRuntime()

        def turn(text, voice):
            if voice:
                return runtime.voice_reply(text)
            reply = runtime.router.route(text, session=runtime.session)['reply']
            runtime.session.remember_reply(text, reply)
            return reply['text']

        try:
            turn(initial, index % 2)
            if expected is None:
                runtime.session.reset()
            answer = turn(question, not index % 2)
            if expected is None:
                ok = 'cedar27' not in answer.casefold()
            else:
                ok = expected in answer
            print(index, 'MATCH' if ok else 'MISS', repr(answer[:160]), flush=True)
            if not ok:
                failed.append(index)
        except ValueError as exc:
            print(index, 'ERROR', str(exc)[:40])
            failed.append(index)
        finally:
            runtime.cancel()
            runtime.session.reset()
    return failed


if __name__ == '__main__':
    with owned_model(BASELINE):
        failures = evaluate()
    if failures:
        raise SystemExit(f'Failed recall cases {failures}')
