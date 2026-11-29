from html import escape

from fastapi.responses import HTMLResponse

STYLE = """
body{font-family:Arial,Helvetica,sans-serif;background:#f3f3ee;margin:0;color:#222}
.top{background:#1a3a6c;color:#fff;padding:10px 18px;font-size:18px}
.demo{background:#fff4c2;border-bottom:2px solid #d8b400;padding:6px 18px;font-size:13px}
.wrap{max-width:880px;margin:18px auto;background:#fff;border:1px solid #ccc;padding:18px}
table.f{width:100%;border-collapse:collapse}
table.f td{padding:6px 8px;border-bottom:1px solid #eee;vertical-align:middle}
table.f td.l{width:38%;font-weight:bold;font-size:14px}
input[type=text],input[type=password],select{width:94%;padding:6px;border:1px solid #888}
.err{color:#b00020;font-weight:bold;margin:8px 0}
.ok{color:#0a6b2d;font-weight:bold}
.btn{background:#1a3a6c;color:#fff;border:0;padding:9px 22px;font-size:15px;cursor:pointer}
.steps li{margin:6px 0}
.done{color:#0a6b2d}
a{color:#1a3a6c}
"""


def page(title: str, site: str, body: str) -> HTMLResponse:
    html = f"""<!DOCTYPE html>
<html lang="hi"><head><meta charset="utf-8"><title>{escape(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>{STYLE}</style></head>
<body><div class="top">{escape(site)}</div>
<div class="demo">DEMO: a simulated portal made by Sahayak for testing. It is not a government website
and nothing here is sent to any government office.</div>
<div class="wrap"><h2>{escape(title)}</h2>{body}</div></body></html>"""
    return HTMLResponse(html)


def row(label: str, control: str) -> str:
    return f'<tr><td class="l">{label}</td><td>{control}</td></tr>'


def text(name: str, value: str = "", kind: str = "text") -> str:
    return f'<input type="{kind}" name="{name}" id="{name}" value="{escape(value)}">'


def select(name: str, options: list[tuple[str, str]], value: str = "") -> str:
    items = "".join(
        f'<option value="{escape(v)}"{" selected" if v == value else ""}>{escape(label)}</option>'
        for v, label in options
    )
    return f'<select name="{name}" id="{name}">{items}</select>'


def webforms_hidden() -> str:
    return (
        '<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="/wEPDwUKLTE2MDQ">'
        '<input type="hidden" name="__VIEWSTATEGENERATOR" id="__VIEWSTATEGENERATOR" value="9F3C2A1B">'
        '<input type="hidden" name="__EVENTVALIDATION" id="__EVENTVALIDATION" value="/wEdAAc">'
    )


def captcha_row(base: str, token: str, name: str = "txt_captcha") -> str:
    image = f'<img src="{base}/Captcha.ashx?t={escape(token)}" alt="captcha" height="56"><br>'
    hidden = f'<input type="hidden" name="hd_captcha" value="{escape(token)}">'
    return row("Type the letters shown (अक्षर लिखिए)", image + hidden + text(name))
