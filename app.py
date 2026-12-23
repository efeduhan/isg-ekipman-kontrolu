"""Streamlit arayüzü: python -m streamlit run app.py"""

from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps

from src.report import build_report
from src.rules import (AREAS, CHECK, ITEM_CONF, OK, PERSON_CONF, VIOLATION, Detection,
                       evaluate, filter_detections, overall)

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "models" / "best.pt"
SAMPLE_DIR = ROOT / "samples"
TEST_DIR = ROOT / "data" / "css-data" / "test" / "images"
if not TEST_DIR.is_dir():
    TEST_DIR = SAMPLE_DIR  # veri setini indirmeyenler için örnek test fotoğrafları
COLORS = {OK: (46, 125, 50), VIOLATION: (198, 40, 40), CHECK: (230, 145, 0)}
VERDICTS = {
    OK: ("✅ UYGUN", "Herkesin gerekli ekipmanı görülüyor."),
    VIOLATION: ("⛔ UYGUN DEĞİL", "Eksik ekipman var."),
    CHECK: ("⚠️ KONTROL EDİN", "Bazı ekipmanlardan emin olunamadı, gözle bakın."),
    None: ("❔ KİŞİ BULUNAMADI", "Fotoğrafı gözle kontrol edin."),
}


@st.cache_resource
def load_model(path, modified):
    from ultralytics import YOLO
    return YOLO(path)


def detect(model, image, confidence):
    # augment: model fotoğrafa birkaç boyutta ve aynalanmış olarak bakar, daha az kişi kaçırır
    result = model.predict(image, conf=confidence, augment=True, verbose=False)[0]
    return [Detection(result.names[int(b.cls)], float(b.conf), tuple(b.xyxy[0].tolist()))
            for b in result.boxes]


def list_images(folder):
    return sorted(p for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def draw(image, people, unmatched):
    canvas = image.copy()
    pen = ImageDraw.Draw(canvas)
    width = max(2, canvas.width // 200)
    font = ImageFont.load_default(size=max(14, canvas.width // 32))
    for number, person in enumerate(people, start=1):
        color = COLORS[person.status]
        pen.rectangle(person.box, outline=color, width=width)
        label = f" {number} "
        left, top, right, bottom = pen.textbbox((0, 0), label, font=font)
        x, y = person.box[0], max(person.box[1] - bottom - 4, 0)
        pen.rectangle((x, y, x + right + 4, y + bottom + 4), fill=color)
        pen.text((x + 2, y + 1), label, fill="white", font=font)
    for _, det in unmatched:
        pen.rectangle(det.box, outline=COLORS[VIOLATION], width=width)
    return canvas


def crop_person(image, box):
    pad = 0.05 * (box[3] - box[1])
    return image.crop((max(box[0] - pad, 0), max(box[1] - pad, 0),
                       min(box[2] + pad, image.width), min(box[3] + pad, image.height)))


def show_verdict(status, people):
    title, text = VERDICTS[status]
    color = "#%02x%02x%02x" % COLORS.get(status, (97, 97, 97))
    counts = " · ".join(f"{sum(p.status == s for p in people)} {s}"
                        for s in (OK, VIOLATION, CHECK))
    st.markdown(
        f"<div style='background:{color};color:white;border-radius:12px;padding:18px 22px;"
        f"margin-bottom:14px'><div style='font-size:2rem;font-weight:700'>{title}</div>"
        f"<div>{text}</div><div style='opacity:.85;margin-top:6px'>{len(people)} kişi: "
        f"{counts}</div></div>", unsafe_allow_html=True)


def show_person(number, person, image):
    with st.container(border=True):
        photo, info = st.columns([1, 2])
        photo.image(ImageOps.pad(crop_person(image, person.box), (220, 220), color=(240, 242, 246)), width=110)
        color = {OK: "green", VIOLATION: "red", CHECK: "orange"}[person.status]
        info.markdown(f"**Kişi {number}** :{color}-badge[{person.status}]")
        for name, state in person.items.items():
            mark, word = {"var": ("✅", "var"), "yok": ("❌", "yok"),
                          "belirsiz": ("❔", "emin değil, gözle bakın")}[state]
            info.markdown(f"{mark} {name.capitalize()} {word}")
        if person.near_machine:
            info.caption("🚜 İş makinesine veya araca yakın (yaklaşık)")


def choose_sample(name):
    st.session_state.sample = name


def show_samples():
    samples = list_images(SAMPLE_DIR)
    if not samples:
        return
    columns = st.columns(4)
    for i, path in enumerate(samples):
        with columns[i % 4]:
            st.image(ImageOps.fit(Image.open(path).convert("RGB"), (320, 240)), width="stretch")
            st.button(f"Örnek {i + 1}", key=path.name, width="stretch",
                      on_click=choose_sample, args=(path.name,))


st.set_page_config(page_title="İSG ekipman kontrolü", page_icon="🦺", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("<style>.block-container{padding-top:2rem}</style>", unsafe_allow_html=True)
st.title("🦺 İSG ekipman kontrolü")
st.caption("Fotoğraftaki her kişinin baret ve yeleğini kontrol eder, alana girişe uygun mu söyler.")

if not MODEL_PATH.exists():
    st.warning("Eğitilmiş model bulunamadı: models/best.pt. Önce train.py çalıştırılmalı.")
    st.stop()

area = st.sidebar.selectbox("Bölge", list(AREAS))
source = st.sidebar.radio("Fotoğraf", ["Yükle", "Test setinden seç"])
with st.sidebar.expander("Gelişmiş ayarlar"):
    st.caption("Modelin bundan daha düşük güvenle bulduğu nesneler yok sayılır. "
               "Hazır değerler doğrulama setinde seçildi.")
    confidence = st.slider("Kişi güven eşiği", 0.10, 0.90, PERSON_CONF, 0.05)
    item_confidence = st.slider("Ekipman güven eşiği", 0.05, 0.90, ITEM_CONF, 0.05)

chosen = None
if source == "Yükle":
    chosen = st.sidebar.file_uploader("Fotoğraf yükle", type=["jpg", "jpeg", "png"])
    sample = st.session_state.get("sample")
    if chosen is None and sample:
        chosen = SAMPLE_DIR / sample
        st.sidebar.button("← Örneklere dön", on_click=choose_sample, args=(None,))
    elif chosen is None:
        st.info("Soldan bir fotoğraf yükleyin ya da aşağıdaki örneklerden birini seçin.")
        show_samples()
else:
    names = [p.name for p in list_images(TEST_DIR)]
    if names:
        chosen = TEST_DIR / st.sidebar.selectbox("Test fotoğrafı", names)
    else:
        st.info("Test seti bu bilgisayarda yok. 'Yükle' seçeneğini kullanın.")

if chosen is None:
    st.stop()

try:
    image = ImageOps.exif_transpose(Image.open(chosen)).convert("RGB")
except (OSError, SyntaxError, ValueError):
    st.error("Bu dosya açılamadı. Bozuk olabilir, başka bir JPG veya PNG fotoğraf deneyin.")
    st.stop()
model = load_model(str(MODEL_PATH), MODEL_PATH.stat().st_mtime)
found = detect(model, image, min(confidence, item_confidence))
people, unmatched = evaluate(filter_detections(found, confidence, item_confidence), AREAS[area])

left, right = st.columns([3, 2], gap="large")
with left:
    # fotoğraf ekrana kaydırmadan sığsın diye yükseklik 560 piksel ile sınırlanır
    st.image(draw(image, people, unmatched), width=int(560 * image.width / image.height))
with right:
    show_verdict(overall(people, unmatched), people)
    for name, _ in unmatched:
        st.error(f"Kişiyle eşleşmeyen bir ihlal var: {name} yok.")
    for number, person in enumerate(people, start=1):
        show_person(number, person, image)

st.subheader("Rapor")
report = build_report(people, unmatched, area)
st.text(report)
st.download_button("Raporu indir", report, file_name="isg-raporu.txt")
