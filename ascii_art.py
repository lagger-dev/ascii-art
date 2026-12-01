"""ascii-art: превращает картинку в текстовый рисунок.

Примеры:
    python ascii_art.py photo.jpg
    python ascii_art.py photo.png -w 120 --charset detailed
    python ascii_art.py photo.jpg -o art.txt --invert
    python ascii_art.py photo.jpg --color -o art.html
"""
import argparse
import html
import sys
from pathlib import Path

from PIL import Image, ImageOps

CHARSETS = {
    "simple": " .:-=+*#%@",
    "detailed": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "blocks": " ░▒▓█",
}

# Символы примерно в два раза выше, чем широкие, поэтому картинку нужно сжимать по высоте
CHAR_ASPECT = 0.5


def load_image(path):
    try:
        img = Image.open(path)
    except FileNotFoundError:
        sys.exit(f"Файл не найден: {path}")
    except Exception:
        sys.exit("Не получилось открыть картинку. Поддерживаются JPG, PNG, WEBP, BMP и GIF (первый кадр).")
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        # прозрачный фон делаем белым, иначе он станет чёрным
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        bg.alpha_composite(rgba)
        img = bg
    return img.convert("RGB")


def resize(img, width):
    w, h = img.size
    height = max(1, round(h / w * width * CHAR_ASPECT))
    return img.resize((width, height), Image.LANCZOS)


def to_gray(img):
    return ImageOps.grayscale(img)


def render_text(img, charset, invert=False, contrast=False):
    gray = to_gray(img)
    if contrast:
        gray = ImageOps.autocontrast(gray, cutoff=1)
    chars = charset[::-1] if invert else charset
    scale = (len(chars) - 1) / 255
    lines = []
    px = gray.load()
    for y in range(gray.height):
        row = []
        for x in range(gray.width):
            row.append(chars[round(px[x, y] * scale)])
        lines.append("".join(row).rstrip())
    return "\n".join(lines)


def render_html(img, charset, invert=False):
    """Цветной вариант: каждый символ окрашен цветом пикселя, результат - HTML-страница."""
    gray = to_gray(img)
    chars = charset[::-1] if invert else charset
    scale = (len(chars) - 1) / 255
    rgb = img.load()
    gpx = gray.load()
    rows = []
    for y in range(img.height):
        cells = []
        for x in range(img.width):
            r, g, b = rgb[x, y]
            ch = html.escape(chars[round(gpx[x, y] * scale)])
            cells.append(f'<span style="color:rgb({r},{g},{b})">{ch}</span>')
        rows.append("".join(cells))
    body = "\n".join(rows)
    return (
        "<!DOCTYPE html>\n<html lang=\"ru\"><head><meta charset=\"utf-8\">"
        "<title>ascii-art</title></head>"
        "<body style=\"background:#000;margin:0\">"
        f"<pre style=\"font:10px/10px monospace;margin:8px\">{body}</pre>"
        "</body></html>\n"
    )


def main():
    parser = argparse.ArgumentParser(description="Превращает картинку в ASCII-арт")
    parser.add_argument("image", help="путь к картинке")
    parser.add_argument("-w", "--width", type=int, default=100, help="ширина в символах (по умолчанию 100)")
    parser.add_argument("--charset", choices=list(CHARSETS), default="simple", help="набор символов")
    parser.add_argument("--chars", help="свой набор символов от самого светлого к самому тёмному")
    parser.add_argument("--invert", action="store_true", help="инвертировать (для тёмного фона в терминале)")
    parser.add_argument("--contrast", action="store_true", help="растянуть контраст, если картинка тусклая")
    parser.add_argument("--color", action="store_true", help="цветной результат, нужен -o с .html")
    parser.add_argument("-o", "--output", help="сохранить в файл вместо вывода в консоль")
    args = parser.parse_args()

    if not 10 <= args.width <= 400:
        sys.exit("Ширина должна быть от 10 до 400 символов.")
    charset = args.chars or CHARSETS[args.charset]
    if len(charset) < 2:
        sys.exit("В наборе символов должно быть хотя бы 2 символа.")

    img = resize(load_image(args.image), args.width)

    if args.color:
        if not args.output or not args.output.lower().endswith((".html", ".htm")):
            sys.exit("Цветной вариант сохраняется в HTML: укажи -o файл.html")
        Path(args.output).write_text(render_html(img, charset, args.invert), encoding="utf-8")
        print(f"Готово: {args.output} (открой в браузере)")
        return

    text = render_text(img, charset, args.invert, args.contrast)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
        print(f"Готово: {args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
