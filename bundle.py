"""Single-file, offline version of the same UI. No external requests on load."""
from base64 import b64encode
from pathlib import Path


def bundle(web=Path("web"), dest=Path("Pressplay.html")):
    def read(name):
        return (web/name).read_text(encoding="utf8")

    page = read("index.html").replace('<link rel="stylesheet" href="style.css">',
                                     "<style>" + read("style.css") + "</style>")
    page = page.replace('<script src="app.js" defer></script>', "")
    for asset in (web/"assets").iterdir():
        if asset.suffix not in (".woff2", ".svg"):
            continue
        mime = "font/woff2" if asset.suffix == ".woff2" else "image/svg+xml"
        page = page.replace("assets/"+asset.name, f"data:{mime};base64," + b64encode(asset.read_bytes()).decode())
    data = read("data.json").replace("<", r"\u003c")
    scripts = "<script>window.PRESSPLAY_DATA=" + data + "</script><script>" + read("app.js") + "</script>"
    licenses = "\n".join(read(f"assets/{name}-LICENSE.txt") for name in ("newsreader", "dm-sans"))
    page = page.replace("</body>", scripts + "\n<!--\n" + licenses.replace("--", "- -") + "\n-->\n</body>")
    dest.write_text(page, encoding="utf8")


if __name__ == "__main__":
    bundle()
