"use strict";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const form = $("#settings");
const names = ["", "Chất lượng ảnh", "Hiệu chỉnh và vùng quan tâm", "Phân bố mức xám",
  "Lọc không gian và định vị mẫu", "Lọc trong miền tần số", "Dò biên và làm nét", "Nén không mất dữ liệu"];
const detectors = ["Canny", "Sobel", "Prewitt", "Laplacian", "Roberts", "Kirsch"];
const variants = [
  {},
  {"01_gray": "Ảnh xám"},
  {"02_overlay": "Lớp phủ ROI", "02_photo": "Hiệu chỉnh Gamma", "02_roi_mask": "Mặt nạ ROI",
    "02_leaf": "Mặt nạ lá", "02_candidate": "Vùng nghi tổn thương"},
  {"03_norm_local": "CLAHE", "03_matched": "Khớp CDF", "03_equalized": "Cân bằng toàn cục", "03_local": "AHE"},
  {"04_spatial_clean": "Lọc Gaussian", "04_location": "Vị trí mẫu", "04_noise_gaussian": "Nhiễu Gaussian mô phỏng",
    "04_gaussian_gaussian": "Lọc nhiễu mô phỏng"},
  {"05_freq_clean": "Lọc thông thấp", spectrum: "Phổ Fourier", "05_transfer": "Hàm truyền",
    "05_filtered_spectrum": "Phổ sau lọc", "05_ringing": "Gợn biên mô phỏng"},
  {"06_edge_canny": "Canny", "06_sharpened": "Kết quả làm nét", "06_laplacian_trial": "Thử Laplace",
    ...Object.fromEntries(detectors.slice(1).map(name => ["06_edge_" + name.toLowerCase(), name]))},
  {"06_sharpened": "Ảnh xám đã kiểm chứng", "02_roi_mask": "Mặt nạ ROI", "06_edge_canny": "Biên Canny"},
];

let result, source, active = 1, busy = false, pendingView;
const format = (value, digits = 3) => Number(value).toLocaleString("vi-VN", {
  minimumFractionDigits:digits, maximumFractionDigits:digits
});
const icon = name => '<svg class="icon" width="16" height="16" aria-hidden="true"><use href="#i-' + name + '"></use></svg>';
const png = key => "data:image/png;base64," + result.images[key];
const signature = data => new URLSearchParams(data).toString();

function syncSliders(changed) {
  for (const [a,b] of [["low","high"], ["canny-low","canny-high"]]) {
    const lower = form.elements[a], upper = form.elements[b];
    if (lower.valueAsNumber >= upper.valueAsNumber) {
      if (changed === lower) lower.value = upper.valueAsNumber - 1;
      else upper.value = lower.valueAsNumber + 1;
    }
  }
  for (const range of $$(".slider input")) {
    const value = range.valueAsNumber;
    range.style.setProperty("--pct", (value - range.min) / (range.max - range.min) * 100 + "%");
    range.parentElement.querySelector("output").value = range.id === "kernel" ? value + " × " + value :
      format(value, Number(range.step) < 1 ? 2 : 0);
  }
  $("#order").parentElement.hidden = $("#family").value !== "butterworth";
  const lo = $("#low").value, hi = $("#high").value;
  $("#roi").value = lo + " – " + hi;
  $(".dual").style.setProperty("--from", lo / 255 * 100 + "%");
  $(".dual").style.setProperty("--pct", hi / 255 * 100 + "%");
  $("#low").style.zIndex = lo > 240 ? 1 : 0;
}
function status() {
  const dirty = result && signature(new FormData(form)) !== result.params;
  $("#state").classList.toggle("pending", !!dirty && !busy);
  $("#state").innerHTML = busy ? "Đang xử lý…" :
    !result ? "Chờ chọn ảnh" : dirty ? icon("info") + "Tham số chưa áp dụng" :
    icon("success") + "Đã xử lý 7/7 bước";
  $("#timing").hidden = busy || !result || dirty;
  if (result) $("#timing span").textContent = format(result.timings.total / 1000, 2) + " giây";
  $("#apply").disabled = busy || !result;
  $("#export").disabled = busy || !result;
  $("#apply span").textContent = busy ? "Đang xử lý…" : "Áp dụng tham số";
  $("#expand").disabled = !result || busy;
  aiPanel.sync(busy);
}

function lock(value) {
  busy = value;
  $("#loading").hidden = !busy;
  $("#viewer").setAttribute("aria-busy", busy);
  for (const el of $$("form input, form select, #reset-controls, #drop, .samples button")) el.disabled = busy;
  status();
}

function showError(message) {
  $("#error").hidden = false;
  $("#error span").textContent = message;
  $("#error").scrollIntoView({block:"nearest"});
}

async function processImage(next, apply = false) {
  if (busy || !next) return;
  $("#error").hidden = true;
  const data = new FormData(form);
  const params = signature(data);
  if (typeof next === "string") data.set("sample",next);
  else {
    if (next.size > 8 * 1024 ** 2) return showError("Ảnh vượt quá giới hạn 8 MB.");
    data.set("image", next);
  }
  lock(true);
  try {
    const response = await fetch("/api/process", {method:"POST",body:data});
    const payload = await response.json();
    if (!response.ok) return showError(payload.error || "Không xử lý được ảnh.");
    const metrics = JSON.parse(atob(payload.files["metrics.json"]));
    source = next;
    result = {...payload, metrics, params};
    for (const btn of $$(".samples button")) btn.setAttribute("aria-pressed", btn.dataset.sample === next);
    const filename = typeof next === "string" ? next + ".jpg" : next.name;
    $("#filename").textContent = filename;
    $("#filename").title = filename;
    const scaled = result.size.join() !== result.original.join();
    $("#size").textContent = (scaled ? "Đã thu nhỏ · " : "") + result.size.join(" × ") + " px";
    $("#size").title = "Kích thước gốc " + result.original.join(" × ") + " px";
    $("#before").src = png("original");
    if (!apply) aiPanel.setImage(png("original"), filename);
    $("#empty").hidden = true;
    $("#compare").hidden = false;
    if (apply && pendingView) selectStage(...pendingView);
    else selectStage(active, $("#variant").value);
    pendingView = null;
    if (apply && matchMedia("(max-width:960px)").matches) $("#stages").scrollIntoView({block:"start"});
  } catch {
    showError("Không nhận được kết quả. Hãy kiểm tra máy chủ AgriLeaf và thử lại.");
  } finally {
    lock(false);
  }
}

function histogramPlot(first, second, cumulative = false) {
  const {histograms} = result;
  const lines = [[first,"#13825e", "M1 · Ảnh xám"]];
  if (second) {
    lines[0][2] = "M2 · Sau Gamma";
    lines.push([second,"#d69237","M3 · CLAHE"]);
  }
  const scale = cumulative ? histograms[first].reduce((a,b) => a+b) :
    Math.max(...lines.flatMap(([name]) => histograms[name]));
  const title = cumulative ? "Phân phối tích lũy (CDF)" : "Histogram mức xám";
  const legend = lines.map(([,color,label]) => '<span><i style="background:' + color + '"></i>' + label + '</span>').join("");
  const paths = lines.map(([name, color]) => {
    let total = 0;
    const values = histograms[name].map((bin,i) => {
      total += bin;
      return (i * 3) + "," + (120 - (cumulative ? total : bin) / scale * 115).toFixed(2);
    });
    const points = values.join(" ");
    return '<polygon fill="' + color + '" opacity=".13" points="0,120 ' + points +
      ' 765,120"/><polyline stroke="' + color + '" fill="none" vector-effect="non-scaling-stroke" stroke-width="1.7" points="' + points + '"/>';
  });
  return '<div class="plot"><div class="row"><b>' + title + '</b><div class="legend">' + legend +
    '</div></div><svg class="chart" viewBox="0 0 765 120" preserveAspectRatio="none" role="img" aria-label="' + title +
    '"><path d="M0 5H765M0 43H765M0 81H765M0 119H765" stroke="#e4eae6" fill="none"/>' +
    paths.join("") + '</svg><div class="ticks"><span>0</span><span>64</span><span>128</span><span>192</span><span>255</span></div></div>';
}

const stat = (label,value,unit="") => '<div class="stat"><dt>' + label + '</dt><dd>' + value + ' <small>' + unit + '</small></dd></div>';
const quality = m => stat("Độ sáng trung bình",format(m.mean,4)) + stat("Phương sai",format(m.variance,4)) +
  stat("Entropy",format(m.entropy),"bit") + stat("Độ sắc nét G",format(m.sharpness,4));

function renderDetails() {
  const {metrics:m,qa} = result;
  const {parameters:p,location:loc,M6,M7} = m;
  const current = m.stages[Math.min(active,6) - 1];
  let stats = quality(current), detail;
  $("#analysis-title").textContent = names[active];
  $("#metric-stage").textContent = "M" + active;
  switch (active) {
    case 1: {
      const flags = {dark:"tối", bright:"sáng gắt", low_contrast:"tương phản thấp", low_entropy:"ít thông tin", blur:"nghi mờ"};
      const issues = Object.keys(qa.flags).filter(k => qa.flags[k]).map(k => flags[k]);
      detail = histogramPlot("01_gray") + "<p>" + (issues.length ? "M1 cảnh báo ảnh " + issues.join(", ") + "." :
        "Các chỉ số nằm trong ngưỡng chất lượng của M1.") + " Độ sáng và phương sai được tính trên thang 0–1.</p>";
      break;
    }
    case 2:
      stats = stat("Gamma",format(p.gamma,2)) + stat("Ngưỡng ROI",p.low + " – " + p.high) +
        stat("Diện tích ROI",format(m.roi_pct,2),"%") + stat("Độ sáng sau Gamma",format(current.mean,4));
      detail = "<p>Màu cam đánh dấu các điểm ảnh nằm trong khoảng mức xám đã chọn sau hiệu chỉnh Gamma. Vùng này có thể bao gồm cả nền.</p>" +
        "<p>Mặt nạ lá và vùng nghi tổn thương được ước lượng riêng từ ảnh RGB gốc.</p>";
      break;
    case 3:
      detail = histogramPlot("02_photo","03_norm_local") + histogramPlot("02_photo","03_norm_local",true) +
        "<p>" + (m.M3.reference === "missing_identity" ? "Thiếu ảnh tham chiếu nên bước khớp CDF được bỏ qua." :
          "M3 dùng ảnh tham chiếu để khớp CDF trước khi tăng tương phản cục bộ.") +
        (m.M3.constant_bypass ? " Ảnh có mức xám đồng nhất nên hệ thống giữ nguyên." : " Chỉ số trên đo đầu ra CLAHE.") + "</p>";
      break;
    case 4: {
      const psnr = m.M4.psnr_db;
      const values = (key, label) => "<tr><td>" + label + "</td>" + ["mean","binomial","gaussian","median"].map(k =>
        "<td>" + (psnr[key][k] === "inf" ? "∞" : format(psnr[key][k],2)) + "</td>").join("") + "</tr>";
      const box = loc.candidate;
      detail = "<b>PSNR trên nhiễu mô phỏng (dB)</b><table><thead><tr><th>Nhiễu</th><th>TB</th><th>Nhị thức</th><th>Gaussian</th><th>Trung vị</th></tr></thead><tbody>" +
        values("gaussian","Gaussian") + values("salt_pepper","Muối tiêu") + "</tbody></table><p>Ảnh chuyển sang M5 dùng bộ lọc Gaussian " +
        p.kernel + " × " + p.kernel + ", σ = " + format(p.sigma,1) + " trên ảnh M3 chưa thêm nhiễu.</p><p><b>Định vị mẫu</b> · " +
        (loc.status === "missing_template" ? "Thiếu tệp mẫu tham chiếu." :
          loc.matches.length ? loc.matches.length + " vị trí vượt ngưỡng (khung xanh)." : "Không có vị trí vượt ngưỡng.") +
        (box ? " Ứng viên tốt nhất ở (" + box.x + ", " + box.y + "), ZNCC " + format(box.zncc) + "." : "") + "</p>";
      break;
    }
    case 5: {
      const filters = {ideal:"Lý tưởng", gaussian:"Gaussian", butterworth:"Butterworth"};
      const f = m.M5[p.family];
      detail = "<p><b>" + filters[p.family] + "</b> · D₀ = " + format(p.d0,2) + " chu kỳ/pixel" +
        (p.family === "butterworth" ? ", bậc " + p.order : "") + ". Các chỉ số trên đo ảnh sau lọc thông thấp.</p>" +
        "<p>Ảnh gợn biên mô phỏng gồm ba hàng từ trên xuống tương ứng với bộ lọc lý tưởng, Gaussian và Butterworth. Đáp ứng bước của bộ lọc đã chọn chạy từ " +
        format(f.min_step,2) + " đến " + format(f.max_step,2) + " trên thang 0–255.</p>";
      break;
    }
    case 6: {
      const reasons = {applied:"Đã áp dụng làm nét Laplace.", disabled:"Mức làm nét đang bằng 0.",
        no_change:"Không có điểm ảnh thay đổi.", safety_veto:"Bước bảo vệ chi tiết đã chặn làm nét.",
        upstream_review:"Giữ nguyên ảnh vì bước trước yêu cầu rà soát."};
      stats = stat("Canny thấp / cao",p.canny_low + " / " + p.canny_high) + stat("Mức làm nét",format(p.amount,2)) +
        stat("G trước",format(M6.G.before,4)) + stat("G sau",format(M6.G.applied,4));
      detail = '<div class="gallery">' + detectors.map(name => {
        const key = name.toLowerCase();
        return '<button data-edge="' + key + '"><img alt="" src="' + png("06_edge_" + key) + '">' +
          name + '<small>' + format(M6.edge_pixels[key],0) + ' px</small></button>';
      }).join("") + "</div><p>" + reasons[M6.decision] + " M7 luôn dùng biên Canny. Ảnh thử Laplace chỉ dùng để so sánh.</p>";
      break;
    }
    case 7:
      stats = stat("Dữ liệu thô",format(M7.raw_bytes / 1024,1),"KiB") + stat("Sau nén",format(M7.selected_bytes / 1024,1),"KiB") +
        stat("Tỷ số nén Cr",format(M7.Cr,2),"×") + stat("Tiết kiệm Dr",format(M7.Dr * 100,2),"%");
      detail = "<p><b>Giải nén khớp " + M7.verified_planes + "/3 mảng</b> · ALF2 dùng " +
        (M7.codec === "huffman" ? "Huffman" : "LZW") + " cho ảnh xám, RLE cho mặt nạ ROI và biên Canny.</p>" +
        "<p>Phép kiểm tra so sánh kích thước, kiểu dữ liệu và từng pixel với đầu vào M7. Tệp này không lưu ảnh RGB ban đầu.</p>";
  }
  $("#stats").innerHTML = stats;
  $("#detail").innerHTML = detail;
  $("#analysis").hidden = false;
}

function renderView() {
  if (!result) return;
  const key = $("#variant").value;
  const label = "M" + active + " · " + variants[active][key];
  $("#tag").textContent = label;
  $("#after").alt = label;
  $("#after").src = png(key);
}

function selectStage(stage, view) {
  active = stage;
  const ai = active === 8;
  $("#ai-panel").hidden = !ai;
  $("#viewer").hidden = $("#settings").hidden = ai;
  $("#analysis").hidden = ai || !result;
  $("#export").setAttribute("aria-label", ai ? "Xuất kết quả AI (JSON)" : "Xuất kết quả");
  menu(false);
  status();
  for (const button of $$("#stages button")) {
    if (Number(button.dataset.stage) === active) {
      button.setAttribute("aria-current","step");
    } else button.removeAttribute("aria-current");
  }
  if (ai) return;
  const group = $("#group-" + active);
  if (group) group.open = true;
  if (!result) return;
  const choices = variants[stage];
  $("#views").hidden = Object.keys(choices).length === 1;
  $("#variant").replaceChildren(...Object.entries(choices).map(([key,name]) => new Option(name,key)));
  if (Object.hasOwn(choices,view)) $("#variant").value = view;
  renderView();
  renderDetails();
}

function toggleLarge() {
  const large = $("#viewer").classList.toggle("large");
  const btn = $("#expand");
  btn.title = large ? "Thu nhỏ (Esc)" : "Phóng to";
  btn.setAttribute("aria-label",btn.title);
  btn.innerHTML = icon(large ? "close" : "expand");
  for (const area of $$("header, .intro, #error, .input-panel, #settings, #stages, #analysis")) area.inert = large;
  btn.focus({preventScroll:true});
}

function download(name) {
  if (!result || busy) return;
  const key = $("#variant").value;
  const bytes = atob(name === "view" ? result.images[key] : result.files[name]);
  const type = name === "view" ? "image/png" : name.endsWith(".json") ? "application/json" :
    name.endsWith(".csv") ? "text/csv" : "application/octet-stream";
  const file = new Blob([Uint8Array.from(bytes,c => c.charCodeAt(0))], {type});
  const link = document.createElement("a");
  link.download = name === "view" ? key + ".png" : name;
  link.href = URL.createObjectURL(file);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

function menu(open) {
  $("#menu").hidden = !open;
  $("#export").setAttribute("aria-expanded",open);
}

$("#help").onclick = () => $("#guide").showModal();
$("#guide button").onclick = () => $("#guide").close();
$("#error button").onclick = () => $("#error").hidden = true;
$("#export").onclick = () => active === 8 ? aiPanel.save() : menu($("#menu").hidden);
$("#save-view").onclick = () => download("view");
for (const button of $$("[data-save]")) button.onclick = () => { download(button.dataset.save); menu(false); };
document.addEventListener("click", event => {
  if (!event.target.closest(".exports")) menu(false);
});
document.addEventListener("keydown",event => {
  if (event.key === "Escape") {
    menu(false);
    if ($("#viewer").classList.contains("large")) toggleLarge();
  }
});

$("#drop").onclick = () => $("#file").click();
$("#file").onchange = event => {
  processImage(event.target.files[0]);
  event.target.value = "";
};
for (const button of $$("[data-sample]")) button.onclick = () => processImage(button.dataset.sample);
document.addEventListener("dragover",event => {
  event.preventDefault();
  $("#drop").classList.toggle("over", !!event.target.closest("#drop"));
});
$("#drop").ondragleave = () => $("#drop").classList.remove("over");
document.addEventListener("drop",event => {
  event.preventDefault();
  $("#drop").classList.remove("over");
  if ($("#guide").open || $("#viewer").classList.contains("large")) return;
  if (event.dataTransfer.files.length === 1) processImage(event.dataTransfer.files[0]);
  else showError("Vui lòng chọn một ảnh mỗi lần.");
});
form.oninput = event => {
  syncSliders(event.target);
  const name = event.target.name;
  const stage = Number(event.target.closest("details").id.slice(-1));
  pendingView = [stage, name === "gamma" ? "02_photo" : name === "amount" ? "06_sharpened" : null];
  status();
};
$("#reset-controls").onclick = () => {
  form.reset();
  pendingView = null;
  syncSliders();
  status();
};
form.onsubmit = event => { event.preventDefault(); processImage(source,true); };
$("#variant").onchange = renderView;
$("#detail").onclick = event => {
  const btn = event.target.closest("[data-edge]");
  if (btn) {
    $("#variant").value = "06_edge_" + btn.dataset.edge;
    renderView();
    $("#viewer").scrollIntoView({block:"nearest"});
  }
};
for (const btn of $$("[data-stage]")) btn.onclick = () => selectStage(Number(btn.dataset.stage));
for (const btn of $$("[data-mode]")) btn.onclick = () => {
  $("#compare").classList.toggle("wipe",btn.dataset.mode === "wipe");
  for (const option of $$("[data-mode]")) option.setAttribute("aria-pressed",option === btn);
};
$("#wipe").oninput = event => $("#compare").style.setProperty("--split",event.target.value + "%");
$("#expand").onclick = toggleLarge;

syncSliders();
selectStage(location.hash === "#ai" ? 8 : 1);
status();
const first = $("[data-sample]");
if (first) processImage(first.dataset.sample);
