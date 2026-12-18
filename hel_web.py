

import threading
import webbrowser
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

# -------------------- 1. القواميس والقوائم (التجربة 2 و 3) --------------------
# أسعار القطع الأساسية (بالدولار)
garment_prices = {
    'tshirt': 15.0,
    'shirt': 22.0,
    'hoodie': 35.0,
    'jeans': 30.0
}

# أسماء القطع للعرض في الموقع
garment_names = {
    'tshirt': 'تيشيرت',
    'shirt': 'قميص',
    'hoodie': 'هودي',
    'jeans': 'جينز'
}

# الألوان المتوفرة (اسم اللون: كود اللون)
colors = {
    'navy': '#182238',
    'black': '#0d0e11',
    'cream': '#f0ebe3',
    'cocoa': '#5c4033',
    'gold': '#a67c52',
    'forest': '#1f3a2e'
}

# قاموس يحتوي على قوائم لحفظ أسعار كل قطعة
prices_by_garment = {
    'tshirt': [],
    'shirt': [],
    'hoodie': [],
    'jeans': []
}

# قوائم ومتغيرات لحفظ الطلبات (التجربة 1 و 2)
all_prices = []        # قائمة كل الأسعار
all_levels = []        # قائمة التصنيفات (BUDGET / STANDARD / PREMIUM)
design_lines = []      # قائمة أسطر التقرير النصي
design_count = 0       # عدّاد عدد التصاميم

low_limit_usd = 25.0
high_limit_usd = 80.0
REPORT_FILE = 'hel_report.txt'


# -------------------- 2. الدوال البرمجية (التجربة 2 و 3) --------------------
def calculate_design_price(base_price, add_text, add_logo, quantity):
    """حساب السعر الكلي للتصميم مع الإضافات والخصم."""
    unit_price = base_price
    if add_text:
        unit_price = unit_price + 3.0    # +3$ عند إضافة نص
    if add_logo:
        unit_price = unit_price + 5.0    # +5$ عند إضافة شعار

    total = unit_price * quantity
    # خصم 10% إذا كانت الكمية 5 أو أكثر والسعر 100$ أو أكثر
    if quantity >= 5 and total >= 100:
        total = total * 0.90
    return total


def average_price(values):
    """حساب معدل القائمة (يرجع 0 إذا كانت فارغة لتجنب القسمة على صفر)."""
    if len(values) == 0:
        return 0.0
    return sum(values) / len(values)


def classify_order(total, lower, upper):
    """تصنيف الطلب حسب السعر: BUDGET أو STANDARD أو PREMIUM."""
    if total < lower:
        return 'BUDGET'
    elif total > upper:
        return 'PREMIUM'
    else:
        return 'STANDARD'


def count_levels(levels):
    """إرجاع قاموس بعدد مرات تكرار كل تصنيف."""
    counts = {'BUDGET': 0, 'STANDARD': 0, 'PREMIUM': 0}
    for level in levels:
        counts[level] = counts[level] + 1
    return counts


def save_and_read_report():
    """حفظ التقرير في ملف نصي ثم قراءته وإرجاع محتواه (التجربة 3)."""
    if len(all_prices) == 0:
        return 'لا توجد تصاميم محفوظة بعد.'

    avg = average_price(all_prices)
    lowest = min(all_prices)
    highest = max(all_prices)
    summary = count_levels(all_levels)

    # الكتابة إلى الملف النصي بوضع 'w'
    with open(REPORT_FILE, 'w', encoding='utf-8') as file:
        file.write('=== HEL Studio Design Report ===\n')
        for line in design_lines:
            file.write(line + '\n')

        file.write('\n--- Garment Breakdown ---\n')
        for name, g_prices in prices_by_garment.items():
            g_avg = average_price(g_prices)
            file.write(f'{name}: {len(g_prices)} order(s), avg=${g_avg:.2f}\n')

        file.write('\n--- Overall Summary ---\n')
        file.write(f'Total designs: {design_count}\n')
        file.write(f'Average cost: ${avg:.2f}\n')
        file.write(f'Lowest cost: ${lowest:.2f}\n')
        file.write(f'Highest cost: ${highest:.2f}\n')
        file.write(f'Level summary: {summary}\n')

    # قراءة الملف النصي بوضع 'r' وإرجاع الأسطر
    lines_read = []
    with open(REPORT_FILE, 'r', encoding='utf-8') as file:
        for line in file:
            lines_read.append(line.strip())
    return '\n'.join(lines_read)


# -------------------- 3. مسارات الموقع (Flask Routes) --------------------
@app.route('/')
def home():
    """عرض صفحة الموقع وتمرير القواميس من بايثون."""
    return render_template_string(
        HTML_PAGE,
        garment_names=garment_names,
        garment_prices=garment_prices,
        colors=colors,
        report_text=save_and_read_report()
    )


@app.route('/add_design', methods=['POST'])
def add_design():
    """استلام التصميم من الموقع، حسابه بدوال بايثون، وحفظ التقرير."""
    global design_count
    data = request.get_json(silent=True) or {}

    garment = data.get('garment', 'tshirt')
    if garment not in garment_prices:
        return jsonify({'ok': False, 'message': 'القطعة غير موجودة'}), 400

    color_name = data.get('color_name', 'navy')
    color_hex = colors.get(color_name, data.get('color_hex', '#182238'))
    side = data.get('side', 'front')
    custom_text = data.get('text', '').strip()
    has_text = (len(custom_text) > 0)
    has_logo = bool(data.get('has_logo', False))
    quantity = int(data.get('quantity', 1))
    if quantity < 1:
        quantity = 1

    # استدعاء دوال التجربة 2 و 3
    base = garment_prices[garment]
    total = calculate_design_price(base, has_text, has_logo, quantity)
    level = classify_order(total, low_limit_usd, high_limit_usd)

    # تحديث العدّاد والقوائم وقاموس القوائم
    design_count += 1
    all_prices.append(total)
    all_levels.append(level)
    prices_by_garment[garment].append(total)

    text_label = custom_text if has_text else 'None'
    line = (
        f'Design #{design_count}: {garment} | color={color_name} ({color_hex}) '
        f'| side={side} | text={text_label} | qty={quantity} '
        f'| total=${total:.2f} | level={level}'
    )
    design_lines.append(line)

    report_text = save_and_read_report()
    return jsonify({
        'ok': True,
        'message': f'تمت الإضافة: ${total:.2f} ({level})',
        'report': report_text
    })


@app.route('/clear_designs', methods=['POST'])
def clear_designs():
    """مسح جميع الطلبات وتصفير القوائم."""
    global design_count
    all_prices.clear()
    all_levels.clear()
    design_lines.clear()
    for name in prices_by_garment:
        prices_by_garment[name].clear()
    design_count = 0
    return jsonify({'ok': True, 'report': 'لا توجد تصاميم محفوظة بعد.'})


# -------------------- 4. واجهة الموقع (HTML + CSS + JS) --------------------
HTML_PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>هيل | HEL — استوديو تصميم الملابس</title>
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;900&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg:#0d0e11; --surface:#141a29; --surface2:#1d263b;
      --cocoa:#5c4033; --gold:#a67c52; --text:#f0ebe3;
      --muted:#98a2b3; --border:rgba(240,235,227,0.14);
    }
    * { box-sizing:border-box; }
    body {
      margin:0; height:100dvh; overflow:hidden; background:var(--bg); color:var(--text);
      font-family:'Cairo',system-ui,sans-serif; display:grid; grid-template-rows:56px 1fr;
    }
    .header {
      display:flex; align-items:center; justify-content:space-between; gap:8px;
      padding:0 14px; background:var(--surface); border-bottom:1px solid var(--border);
    }
    .brand { font-size:17px; font-weight:900; }
    .brand span { color:var(--gold); font-size:13px; }
    .group { display:flex; gap:4px; background:var(--bg); padding:3px; border-radius:10px; border:1px solid var(--border); }
    .btn {
      border:1px solid transparent; background:transparent; color:var(--muted);
      font:700 12px inherit; padding:6px 11px; border-radius:8px; cursor:pointer;
    }
    .btn:hover, .btn.active { background:var(--surface2); color:var(--text); border-color:var(--gold); }
    .btn-main { background:linear-gradient(135deg,#7d5843,var(--cocoa)); color:var(--text); border-color:var(--gold); }
    .btn-surface { background:var(--surface2); color:var(--text); border-color:var(--border); }
    .btn-danger { background:rgba(160,65,65,0.25); color:#f5d0d0; border-color:rgba(160,65,65,0.5); }

    .workspace { display:grid; grid-template-columns:300px 1fr 310px; min-height:0; }
    .panel {
      background:var(--surface); padding:12px; overflow-y:auto;
      display:flex; flex-direction:column; gap:10px;
    }
    .panel-right { border-left:1px solid var(--border); }
    .panel-left { border-right:1px solid var(--border); }
    .card { background:var(--bg); border:1px solid var(--border); border-radius:12px; padding:10px; display:flex; flex-direction:column; gap:8px; }
    .title { font-size:12px; font-weight:900; color:var(--gold); }
    .row { display:flex; align-items:center; justify-content:space-between; gap:6px; }
    .swatches { display:grid; grid-template-columns:repeat(6,1fr); gap:6px; }
    .swatch { aspect-ratio:1; border-radius:7px; border:1px solid rgba(255,255,255,0.22); cursor:pointer; }
    .swatch.active { outline:2px solid var(--gold); outline-offset:1px; }
    .input { width:100%; background:var(--surface2); border:1px solid var(--border); color:var(--text); font:600 12px inherit; padding:7px 9px; border-radius:8px; }
    .upload { border:1.5px dashed var(--gold); background:rgba(92,64,51,0.16); border-radius:10px; padding:9px; text-align:center; font-size:12px; font-weight:700; cursor:pointer; }

    .stage {
      display:flex; align-items:center; justify-content:center; padding:14px;
      background-image:radial-gradient(rgba(166,124,82,0.14) 1px,transparent 1px); background-size:24px 24px;
    }
    canvas {
      max-width:100%; max-height:100%; aspect-ratio:1; border-radius:16px;
      border:1px solid var(--border); box-shadow:0 20px 50px rgba(0,0,0,0.6);
      background:radial-gradient(circle at 50% 40%,#1d263b55,#0d0e11ee);
    }
    pre.report {
      margin:0; padding:10px; border-radius:10px; background:var(--bg); border:1px solid var(--border);
      color:var(--text); font:600 11.5px/1.7 monospace; white-space:pre-wrap; direction:ltr; text-align:left;
      flex:1; overflow-y:auto;
    }
    .status-msg { font-size:12px; font-weight:700; color:#e5c39b; min-height:20px; }

    @media (max-width:960px) {
      body { height:auto; overflow:auto; }
      .workspace { grid-template-columns:1fr; }
      .panel-right, .panel-left { border:none; border-top:1px solid var(--border); }
    }
  </style>
</head>
<body>
  <header class="header">
    <div class="brand">هيل <span>| HEL Studio</span></div>
    <div class="group" id="garmentBtns">
      {% for key, label in garment_names.items() %}
      <button class="btn {{ 'active' if key == 'tshirt' else '' }}" data-g="{{ key }}" onclick="setGarment('{{ key }}')">
        {{ label }} (${{ "%.0f"|format(garment_prices[key]) }})
      </button>
      {% endfor %}
    </div>
    <div class="group">
      <button class="btn active" id="frontBtn" onclick="setSide('front')">أمام</button>
      <button class="btn" id="backBtn" onclick="setSide('back')">خلف</button>
    </div>
    <button class="btn btn-main" onclick="exportPNG()">تصدير PNG</button>
  </header>

  <div class="workspace">
    <!-- لوحة أدوات التصميم -->
    <aside class="panel panel-right">
      <div class="card">
        <span class="title">1. لون القماش</span>
        <div class="swatches" id="swatchBtns">
          {% for name, hex_code in colors.items() %}
          <button class="swatch {{ 'active' if name == 'navy' else '' }}" title="{{ name }}"
                  style="background:{{ hex_code }};" onclick="setColor('{{ name }}','{{ hex_code }}',this)"></button>
          {% endfor %}
        </div>
      </div>

      <div class="card">
        <span class="title">2. نص على القطعة (+3$)</span>
        <input id="txtIn" class="input" placeholder="اكتب النص (مثلاً HEL 2026)" oninput="draw()">
        <div class="row">
          <span style="font-size:11px;color:var(--muted);">لون النص</span>
          <input type="color" id="txtCol" value="#f0ebe3" oninput="draw()">
        </div>
      </div>

      <div class="card">
        <span class="title">3. شعار / صورة (+5$)</span>
        <label class="upload">+ رفع شعار<input type="file" accept="image/*" hidden onchange="loadLogo(event)"></label>
        <button class="btn btn-surface" onclick="removeLogo()">إزالة الشعار</button>
      </div>

      <div class="card">
        <span class="title">4. الكمية وحفظ الطلب</span>
        <div class="row">
          <span style="font-size:11px;color:var(--muted);">العدد (خصم 10% لـ 5 قطع فأكثر)</span>
          <input id="qtyIn" type="number" class="input" style="width:74px;text-align:center;" value="1" min="1">
        </div>
        <button class="btn btn-main" onclick="submitDesign()">+ إضافة التصميم للتقرير (Python)</button>
        <div class="status-msg" id="statusMsg"></div>
      </div>
    </aside>

    <!-- منطقة معاينة القطعة -->
    <main class="stage">
      <canvas id="canvas" width="760" height="760"></canvas>
    </main>

    <!-- لوحة التقرير المقروءة من ملف hel_report.txt عبر بايثون -->
    <aside class="panel panel-left">
      <div class="row">
        <span class="title">تقرير بايثون (hel_report.txt)</span>
        <button class="btn btn-danger" onclick="clearAll()">تصفير</button>
      </div>
      <pre class="report" id="reportBox">{{ report_text }}</pre>
    </aside>
  </div>

  <script>
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');
    let garment = 'tshirt', side = 'front', colorName = 'navy', colorHex = '#182238', logoImg = null;

    function garmentPath(g, s) {
      const p = new Path2D();
      if (g === 'tshirt') {
        p.moveTo(305,115); p.quadraticCurveTo(380, s==='front'?168:135, 455,115);
        p.lineTo(555,150); p.lineTo(665,270); p.lineTo(598,350); p.lineTo(532,295);
        p.lineTo(540,660); p.quadraticCurveTo(380,676, 220,660);
        p.lineTo(228,295); p.lineTo(162,350); p.lineTo(95,270); p.lineTo(205,150);
      } else if (g === 'shirt') {
        p.moveTo(310,110); p.quadraticCurveTo(380, s==='front'?165:132, 450,110);
        p.lineTo(555,145); p.lineTo(670,550); p.lineTo(612,568); p.lineTo(532,290);
        p.lineTo(542,650); p.quadraticCurveTo(380,688, 218,650);
        p.lineTo(228,290); p.lineTo(148,568); p.lineTo(90,550); p.lineTo(205,145);
      } else if (g === 'hoodie') {
        const top = s==='back' ? 42 : 58;
        p.moveTo(295,130); p.bezierCurveTo(310,top, 450,top, 465,130);
        p.lineTo(560,160); p.lineTo(670,560); p.lineTo(608,580); p.lineTo(536,310);
        p.lineTo(544,655); p.lineTo(216,655); p.lineTo(224,310);
        p.lineTo(152,580); p.lineTo(90,560); p.lineTo(200,160);
      } else {
        p.moveTo(232,100); p.lineTo(528,100); p.lineTo(552,265); p.lineTo(532,684);
        p.lineTo(410,684); p.lineTo(385,322); p.lineTo(375,322);
        p.lineTo(350,684); p.lineTo(228,684); p.lineTo(208,265);
      }
      p.closePath();
      return p;
    }

    function draw() {
      ctx.clearRect(0, 0, 760, 760);
      const path = garmentPath(garment, side);

      ctx.save();
      ctx.shadowColor = 'rgba(0,0,0,0.55)'; ctx.shadowBlur = 28; ctx.shadowOffsetY = 14;
      ctx.fillStyle = colorHex; ctx.fill(path);
      ctx.restore();

      ctx.save();
      ctx.clip(path);
      ctx.fillStyle = colorHex; ctx.fillRect(0, 0, 760, 760);

      const shade = ctx.createLinearGradient(110, 90, 650, 660);
      shade.addColorStop(0, 'rgba(255,255,255,0.12)');
      shade.addColorStop(0.5, 'transparent');
      shade.addColorStop(1, 'rgba(0,0,0,0.28)');
      ctx.fillStyle = shade; ctx.fillRect(0, 0, 760, 760);

      if (logoImg) {
        const r = Math.min(180 / logoImg.width, 180 / logoImg.height);
        const w = logoImg.width * r, h = logoImg.height * r;
        ctx.drawImage(logoImg, 380 - w/2, 340 - h/2, w, h);
      }

      const txt = document.getElementById('txtIn').value.trim();
      if (txt) {
        ctx.font = '800 44px Cairo, sans-serif';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = document.getElementById('txtCol').value;
        ctx.fillText(txt, 380, logoImg ? 475 : 355);
      }
      ctx.restore();

      ctx.strokeStyle = 'rgba(240,235,227,0.22)'; ctx.lineWidth = 2; ctx.stroke(path);
    }

    function setGarment(g) {
      garment = g;
      document.querySelectorAll('#garmentBtns .btn').forEach(b => b.classList.toggle('active', b.dataset.g === g));
      draw();
    }

    function setSide(s) {
      side = s;
      document.getElementById('frontBtn').classList.toggle('active', s === 'front');
      document.getElementById('backBtn').classList.toggle('active', s === 'back');
      draw();
    }

    function setColor(name, hex, btn) {
      colorName = name; colorHex = hex;
      document.querySelectorAll('#swatchBtns .swatch').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      draw();
    }

    function loadLogo(e) {
      const f = e.target.files[0]; if (!f) return;
      const r = new FileReader();
      r.onload = () => { const im = new Image(); im.onload = () => { logoImg = im; draw(); }; im.src = r.result; };
      r.readAsDataURL(f); e.target.value = '';
    }

    function removeLogo() { logoImg = null; draw(); }

    async function submitDesign() {
      const payload = {
        garment, side,
        color_name: colorName,
        color_hex: colorHex,
        text: document.getElementById('txtIn').value,
        has_logo: Boolean(logoImg),
        quantity: Number(document.getElementById('qtyIn').value || 1)
      };
      const res = await fetch('/add_design', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
      });
      const out = await res.json();
      document.getElementById('statusMsg').textContent = out.message || '';
      if (out.report) document.getElementById('reportBox').textContent = out.report;
    }

    async function clearAll() {
      const out = await (await fetch('/clear_designs', { method: 'POST' })).json();
      document.getElementById('reportBox').textContent = out.report;
      document.getElementById('statusMsg').textContent = 'تم تصفير التقرير';
    }

    function exportPNG() {
      const a = document.createElement('a');
      a.download = `HEL_${garment}_${side}.png`;
      a.href = canvas.toDataURL('image/png');
      a.click();
    }

    draw();
  </script>
</body>
</html>
"""


# -------------------- 5. تشغيل السيرفر وفتح المتصفح تلقائياً --------------------
if __name__ == '__main__':
    url = 'http://127.0.0.1:5000'
    print(f'HEL Studio running at: {url}')
    # يفتح المتصفح تلقائياً بعد ثانية واحدة من التشغيل
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(debug=False, port=5000)
