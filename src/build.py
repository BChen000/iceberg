import base64, pathlib
S = pathlib.Path(__file__).resolve().parent
img = base64.b64encode((S / "berg.webp").read_bytes()).decode()
data = "\n".join((S / f"t{i}.js").read_text(encoding="utf8") for i in range(1, 6))
html = (S / "template.html").read_text(encoding="utf8")
html = html.replace("__BERG__", "data:image/webp;base64," + img, 1)
html = html.replace("/*__DATA__*/", data, 1)
html = html.replace("/*__ENGINE__*/", (S / "engine.js").read_text(encoding="utf8"), 1)
html = html.replace("/*__WIKI__*/", (S / "wiki.js").read_text(encoding="utf8"), 1)
(S.parent / "index.html").write_text(html, encoding="utf8")
print("index.html", len(html.encode()), "bytes")
