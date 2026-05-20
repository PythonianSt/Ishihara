import streamlit as st
import openai
import re
import time
import base64
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import io
import random
import math

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Color Blindness Test | Thai Campus",
    page_icon="👁️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ─── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Sarabun:wght@300;400;600;700&family=Kanit:wght@400;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Sarabun', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    min-height: 100vh;
}

h1, h2, h3 {
    font-family: 'Kanit', sans-serif !important;
}

.hero-title {
    font-family: 'Kanit', sans-serif;
    font-size: 2.2rem;
    font-weight: 700;
    color: #ffffff;
    text-align: center;
    margin-bottom: 0.2rem;
    text-shadow: 0 2px 20px rgba(0,200,255,0.4);
}

.hero-sub {
    text-align: center;
    color: #90caf9;
    font-size: 1rem;
    margin-bottom: 2rem;
}

.card {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.15);
    border-radius: 16px;
    padding: 1.8rem;
    margin-bottom: 1.2rem;
    backdrop-filter: blur(10px);
}

.step-badge {
    display: inline-block;
    background: linear-gradient(135deg, #00b4d8, #0077b6);
    color: white;
    border-radius: 50%;
    width: 32px;
    height: 32px;
    line-height: 32px;
    text-align: center;
    font-weight: 700;
    font-size: 0.9rem;
    margin-right: 10px;
}

.result-box {
    border-radius: 14px;
    padding: 1.5rem;
    margin-top: 1rem;
}

.result-normal {
    background: rgba(0, 200, 100, 0.15);
    border: 1px solid rgba(0,200,100,0.4);
}

.result-mild {
    background: rgba(255, 200, 0, 0.15);
    border: 1px solid rgba(255,200,0,0.4);
}

.result-severe {
    background: rgba(255, 80, 80, 0.15);
    border: 1px solid rgba(255,80,80,0.4);
}

.stButton > button {
    background: linear-gradient(135deg, #00b4d8, #0077b6) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'Kanit', sans-serif !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    padding: 0.6rem 2rem !important;
    transition: all 0.2s !important;
    box-shadow: 0 4px 15px rgba(0,180,216,0.3) !important;
}

.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 25px rgba(0,180,216,0.5) !important;
}

.stTextInput > div > div > input {
    background: rgba(255,255,255,0.1) !important;
    border: 1px solid rgba(255,255,255,0.25) !important;
    border-radius: 10px !important;
    color: white !important;
    font-family: 'Sarabun', sans-serif !important;
}

.stRadio > div {
    background: rgba(255,255,255,0.05);
    border-radius: 10px;
    padding: 0.5rem;
}

.stRadio label {
    color: white !important;
    font-family: 'Sarabun', sans-serif !important;
    font-size: 1rem !important;
}

label {
    color: #b0d4f1 !important;
    font-family: 'Sarabun', sans-serif !important;
}

.progress-track {
    background: rgba(255,255,255,0.1);
    border-radius: 10px;
    height: 8px;
    margin: 1rem 0;
}

.ishihara-caption {
    text-align: center;
    color: #90caf9;
    font-size: 0.85rem;
    margin-top: 0.3rem;
}

.gpt-response {
    color: #e0f4ff;
    line-height: 1.8;
    font-size: 1rem;
}

div[data-testid="stMarkdownContainer"] p {
    color: #d0e8ff;
}

.warning-text {
    color: #ffd166;
    font-size: 0.85rem;
}

footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ─── Ishihara Plate Generator ─────────────────────────────────────────────────
def generate_ishihara_plate(number: int, plate_type: str = "red_green", size: int = 300) -> Image.Image:
    """Generate a simplified Ishihara-style color blindness test plate."""
    img = Image.new("RGB", (size, size), (200, 200, 200))
    draw = ImageDraw.Draw(img)
    
    center = size // 2
    radius = size // 2 - 10

    color_schemes = {
        "red_green": {
            "bg_dots": [(180, 130, 100), (160, 110, 80), (200, 150, 120),
                        (170, 140, 90), (190, 160, 110), (210, 170, 130)],
            "number_dots": [(80, 160, 80), (60, 140, 60), (100, 180, 100),
                            (70, 150, 70), (90, 170, 90)],
            "confusion": "Protan/Deutan (Red-Green)"
        },
        "blue_yellow": {
            "bg_dots": [(200, 180, 100), (180, 160, 80), (220, 200, 120)],
            "number_dots": [(60, 100, 200), (40, 80, 180), (80, 120, 220)],
            "confusion": "Tritan (Blue-Yellow)"
        },
    }

    scheme = color_schemes.get(plate_type, color_schemes["red_green"])

    # Draw background circle
    draw.ellipse([center - radius, center - radius,
                  center + radius, center + radius],
                 fill=(200, 195, 190))

    # Number digit map (simple pixel font style)
    digit_masks = {
        0: [(1,0),(2,0),(0,1),(3,1),(0,2),(3,2),(0,3),(3,3),(1,4),(2,4)],
        1: [(2,0),(1,1),(2,1),(2,2),(2,3),(1,4),(2,4),(3,4)],
        2: [(1,0),(2,0),(3,1),(2,2),(1,3),(0,4),(1,4),(2,4),(3,4)],
        3: [(1,0),(2,0),(3,1),(2,2),(3,3),(1,4),(2,4)],
        4: [(0,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2),(3,2),(2,3),(2,4)],
        5: [(0,0),(1,0),(2,0),(3,0),(0,1),(0,2),(1,2),(2,2),(3,3),(0,4),(1,4),(2,4)],
        6: [(1,0),(2,0),(0,1),(0,2),(1,2),(2,2),(0,3),(3,3),(1,4),(2,4)],
        7: [(0,0),(1,0),(2,0),(3,0),(3,1),(2,2),(2,3),(2,4)],
        8: [(1,0),(2,0),(0,1),(3,1),(1,2),(2,2),(0,3),(3,3),(1,4),(2,4)],
        9: [(1,0),(2,0),(0,1),(3,1),(1,2),(2,2),(3,2),(3,3),(1,4),(2,4)],
    }

    np.random.seed(number * 7 + 42)

    # Fill background with colored dots
    for _ in range(900):
        angle = np.random.uniform(0, 2 * math.pi)
        r = np.random.uniform(0, radius - 5)
        x = int(center + r * math.cos(angle))
        y = int(center + r * math.sin(angle))
        dot_r = np.random.randint(5, 11)
        color = random.choice(scheme["bg_dots"])
        jitter = [c + np.random.randint(-15, 15) for c in color]
        jitter = [max(0, min(255, c)) for c in jitter]
        draw.ellipse([x - dot_r, y - dot_r, x + dot_r, y + dot_r],
                     fill=tuple(jitter))

    # Draw number using number_dots
    digits = [int(d) for d in str(number)]
    total_w = len(digits) * 5
    start_x = center - (total_w * 9) // 2

    for di, digit in enumerate(digits):
        mask = digit_masks.get(digit, [])
        ox = start_x + di * 45
        oy = center - 40
        for (gx, gy) in mask:
            px = ox + gx * 12
            py = oy + gy * 18
            if math.hypot(px - center, py - center) < radius - 8:
                dot_r = np.random.randint(9, 14)
                color = random.choice(scheme["number_dots"])
                jitter = [c + np.random.randint(-10, 10) for c in color]
                jitter = [max(0, min(255, c)) for c in jitter]
                draw.ellipse([px - dot_r, py - dot_r,
                               px + dot_r, py + dot_r],
                              fill=tuple(jitter))

    # Smooth edge by masking outside circle
    mask_img = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask_img)
    mask_draw.ellipse([center - radius, center - radius,
                       center + radius, center + radius], fill=255)
    bg = Image.new("RGB", (size, size), (220, 215, 210))
    bg.paste(img, mask=mask_img)
    return bg


def pil_to_base64(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


# ─── Validate Thai Citizen ID ─────────────────────────────────────────────────
def validate_thai_id(cid: str) -> bool:
    cid = cid.replace("-", "").replace(" ", "")
    if not re.fullmatch(r"\d{13}", cid):
        return False
    total = sum(int(cid[i]) * (13 - i) for i in range(12))
    check = (11 - (total % 11)) % 10
    return check == int(cid[12])


# ─── Test Plates Config ───────────────────────────────────────────────────────
PLATES = [
    {"number": 12, "correct": "12", "type": "red_green",
     "label": "แผ่นที่ 1 — เห็นตัวเลขอะไร?"},
    {"number": 8,  "correct": "8",  "type": "red_green",
     "label": "แผ่นที่ 2 — เห็นตัวเลขอะไร?"},
    {"number": 6,  "correct": "6",  "type": "red_green",
     "label": "แผ่นที่ 3 — เห็นตัวเลขอะไร?"},
    {"number": 29, "correct": "29", "type": "red_green",
     "label": "แผ่นที่ 4 — เห็นตัวเลขอะไร?"},
    {"number": 57, "correct": "57", "type": "blue_yellow",
     "label": "แผ่นที่ 5 — เห็นตัวเลขอะไร?"},
]

# ─── Session State Init ───────────────────────────────────────────────────────
for key, val in {
    "page": "register",
    "student_name": "",
    "citizen_id": "",
    "student_id": "",
    "answers": [],
    "current_plate": 0,
    "gpt_result": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ─── GPT Analysis ─────────────────────────────────────────────────────────────
def get_gpt_analysis(name, cid, answers, plates):
    client = openai.OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

    correct = sum(1 for a, p in zip(answers, plates) if a.strip() == p["correct"])
    score = correct / len(plates)

    detail_lines = "\n".join(
        f"  แผ่น {i+1}: ตัวเลขจริง={p['correct']}, ตอบ='{a}', {'✓' if a.strip()==p['correct'] else '✗'}"
        for i, (a, p) in enumerate(zip(answers, plates))
    )

    prompt = f"""คุณเป็นจักษุแพทย์ผู้เชี่ยวชาญในประเทศไทย กำลังวิเคราะห์ผลทดสอบตาบอดสีของนักศึกษา

ข้อมูลนักศึกษา:
- ชื่อ: {name}
- เลขบัตรประชาชน (บางส่วน): {cid[:4]}XXXXXXXXX{cid[-1]}
- คะแนน: {correct}/{len(plates)} ({score*100:.0f}%)

รายละเอียดคำตอบ:
{detail_lines}

กรุณาวิเคราะห์และให้คำแนะนำเป็นภาษาไทย โดยครอบคลุม:
1. สรุปผลการทดสอบ (ปกติ / บอดสีเล็กน้อย / บอดสีรุนแรง)
2. ประเภทของภาวะตาบอดสีที่อาจเป็น (ถ้ามี)
3. ผลกระทบต่อชีวิตประจำวันและการเรียน
4. คำแนะนำต่อไป (ควรพบแพทย์หรือไม่)
5. ข้อความให้กำลังใจ

ตอบสั้นกระชับ อ่านง่าย ใช้ bullet points และ emoji ได้"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=600,
        temperature=0.7,
    )
    return response.choices[0].message.content


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: REGISTER
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state.page == "register":
    st.markdown('<h1 class="hero-title">👁️ ทดสอบภาวะตาบอดสี</h1>', unsafe_allow_html=True)
    st.markdown('<p class="hero-sub">Color Blindness Screening · มหาวิทยาลัย</p>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<span class="step-badge">1</span> **ข้อมูลนักศึกษา**', unsafe_allow_html=True)
    st.markdown("กรุณากรอกข้อมูลก่อนเริ่มการทดสอบ", unsafe_allow_html=True)

    name = st.text_input("ชื่อ-นามสกุล (ภาษาไทย) / Full Name", placeholder="เช่น สมชาย ใจดี")
    cid  = st.text_input("เลขบัตรประจำตัวประชาชน 13 หลัก", placeholder="1-2345-67890-12-3",
                         max_chars=17)
    sid  = st.text_input("รหัสนักศึกษา / Student ID", placeholder="เช่น 6601234567")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("📋 **คำชี้แจง**")
    st.markdown("""
- การทดสอบมี **5 แผ่น** ใช้เวลาประมาณ 3-5 นาที  
- มองภาพในระยะห่างปกติ **ไม่ต้องเดา** ถ้าไม่เห็นตัวเลขให้ตอบ "ไม่เห็น"  
- ผลจะถูกวิเคราะห์โดย AI และไม่ใช่การวินิจฉัยทางการแพทย์
    """)
    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("🚀 เริ่มการทดสอบ"):
        clean_cid = cid.replace("-", "").replace(" ", "")
        if not name.strip():
            st.error("กรุณากรอกชื่อ-นามสกุล")
        elif not validate_thai_id(clean_cid):
            st.error("❌ เลขบัตรประชาชนไม่ถูกต้อง กรุณาตรวจสอบ 13 หลัก")
        elif not sid.strip():
            st.error("กรุณากรอกรหัสนักศึกษา")
        else:
            st.session_state.student_name = name.strip()
            st.session_state.citizen_id   = clean_cid
            st.session_state.student_id   = sid.strip()
            st.session_state.page         = "test"
            st.session_state.current_plate = 0
            st.session_state.answers      = []
            st.rerun()

    st.markdown('<p class="warning-text" style="text-align:center; margin-top:1rem;">🔒 ข้อมูลส่วนตัวของท่านจะถูกเก็บเป็นความลับ</p>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: TEST
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "test":
    idx = st.session_state.current_plate
    total = len(PLATES)

    st.markdown(f'<h1 class="hero-title">👁️ การทดสอบตาบอดสี</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="hero-sub">สวัสดีคุณ {st.session_state.student_name}</p>', unsafe_allow_html=True)

    # Progress bar
    progress = idx / total
    st.markdown(f"""
    <div style="margin: 0.5rem 0 1.2rem;">
        <div style="display:flex; justify-content:space-between; color:#90caf9; font-size:0.85rem; margin-bottom:4px;">
            <span>แผ่นที่ {idx+1} จาก {total}</span>
            <span>{int(progress*100)}% เสร็จแล้ว</span>
        </div>
        <div class="progress-track">
            <div style="background: linear-gradient(90deg, #00b4d8, #0077b6);
                        height:100%; border-radius:10px; width:{progress*100}%;
                        transition: width 0.5s ease;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    plate = PLATES[idx]

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f"**{plate['label']}**")

    # Generate and show plate
    img = generate_ishihara_plate(plate["number"], plate["type"])
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image(img, use_container_width=True)
        st.markdown(f'<p class="ishihara-caption">มองภาพนี้แล้วเห็นตัวเลขอะไร?</p>',
                    unsafe_allow_html=True)

    answer = st.radio(
        "เลือกคำตอบ:",
        options=["ไม่เห็นตัวเลข", "เห็นบางส่วน / ไม่ชัด",
                 plate["correct"], "ตัวเลขอื่น"],
        index=None,
        horizontal=False,
    )

    other_answer = ""
    if answer == "ตัวเลขอื่น":
        other_answer = st.text_input("กรอกตัวเลขที่เห็น:", max_chars=5)

    st.markdown("</div>", unsafe_allow_html=True)

    col_b, col_n = st.columns(2)
    with col_b:
        if idx > 0:
            if st.button("← ย้อนกลับ"):
                st.session_state.current_plate -= 1
                st.session_state.answers.pop()
                st.rerun()
    with col_n:
        btn_label = "ถัดไป →" if idx < total - 1 else "📊 ดูผลการทดสอบ"
        if st.button(btn_label):
            if answer is None:
                st.error("กรุณาเลือกคำตอบก่อน")
            else:
                final_ans = (other_answer if answer == "ตัวเลขอื่น"
                             else ("" if "ไม่เห็น" in answer or "บางส่วน" in answer
                                   else answer))
                st.session_state.answers.append(final_ans)

                if idx < total - 1:
                    st.session_state.current_plate += 1
                    st.rerun()
                else:
                    st.session_state.page = "result"
                    st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE: RESULT
# ═══════════════════════════════════════════════════════════════════════════════
elif st.session_state.page == "result":
    st.markdown('<h1 class="hero-title">📊 ผลการทดสอบ</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="hero-sub">ผลสำหรับคุณ {st.session_state.student_name} · รหัส {st.session_state.student_id}</p>',
                unsafe_allow_html=True)

    answers = st.session_state.answers
    plates  = PLATES
    correct = sum(1 for a, p in zip(answers, plates) if a.strip() == p["correct"])
    score   = correct / len(plates)

    # Score card
    if score >= 0.8:
        result_class = "result-normal"
        result_emoji = "✅"
        result_th    = "การมองเห็นสีปกติ"
    elif score >= 0.5:
        result_class = "result-mild"
        result_emoji = "⚠️"
        result_th    = "อาจมีภาวะตาบอดสีเล็กน้อย"
    else:
        result_class = "result-severe"
        result_emoji = "🔴"
        result_th    = "ควรพบแพทย์เพื่อตรวจเพิ่มเติม"

    st.markdown(f"""
    <div class="card {result_class}" style="text-align:center;">
        <div style="font-size:3rem;">{result_emoji}</div>
        <div style="font-family:'Kanit',sans-serif; font-size:1.5rem; font-weight:700;
                    color:white; margin:0.5rem 0;">{result_th}</div>
        <div style="font-size:1.1rem; color:#c0d8f0;">
            ตอบถูก <strong>{correct}</strong> จาก <strong>{len(plates)}</strong> แผ่น
            ({score*100:.0f}%)
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Answer review
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**📋 รายละเอียดคำตอบ**")
    for i, (a, p) in enumerate(zip(answers, plates)):
        ok = a.strip() == p["correct"]
        icon = "✅" if ok else "❌"
        display_a = a if a else "ไม่เห็นตัวเลข"
        st.markdown(f"{icon} แผ่นที่ {i+1}: ตัวเลขจริง **{p['correct']}** — คำตอบของคุณ: `{display_a}`")
    st.markdown("</div>", unsafe_allow_html=True)

    # GPT Analysis
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown("**🤖 การวิเคราะห์โดย AI (GPT-4o)**")

    if not st.session_state.gpt_result:
        with st.spinner("กำลังวิเคราะห์ผลด้วย AI..."):
            try:
                result_text = get_gpt_analysis(
                    st.session_state.student_name,
                    st.session_state.citizen_id,
                    answers, plates
                )
                st.session_state.gpt_result = result_text
            except Exception as e:
                st.session_state.gpt_result = f"ไม่สามารถเชื่อมต่อ AI ได้: {e}"

    st.markdown(f'<div class="gpt-response">{st.session_state.gpt_result}</div>',
                unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<p class="warning-text" style="text-align:center;">⚕️ ผลนี้ไม่ใช่การวินิจฉัยทางการแพทย์ กรุณาพบแพทย์เพื่อการตรวจที่แม่นยำ</p>',
                unsafe_allow_html=True)

    if st.button("🔄 ทำการทดสอบใหม่"):
        for key in ["answers", "current_plate", "gpt_result", "student_name",
                    "citizen_id", "student_id"]:
            st.session_state[key] = [] if key == "answers" else (0 if key == "current_plate" else "")
        st.session_state.page = "register"
        st.rerun()
