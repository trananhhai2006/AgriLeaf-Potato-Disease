"use strict";

const aiPanel = (() => {
  const byId = id => document.getElementById(id);
  const run = byId("ai-run"), notice = byId("ai-notice");
  const buttonLabel = run.querySelector("span");
  let image, request, output, locked = false;

  function node(tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  }

  function update() {
    run.disabled = locked || !image || !!request;
    byId("ai-pick").disabled = locked;
    byId("ai-start").hidden = !!output || !!request;
    byId("ai-result").hidden = !output;
    byId("ai-report").hidden = !output;
    buttonLabel.textContent = request ? "Đang phân tích…" : output ? "Phân tích lại" : "Phân tích AI";
    byId("ai-panel").setAttribute("aria-busy", !!request);
    if (!byId("ai-panel").hidden) byId("export").disabled = locked || !output;
  }

  function message(text = "", kind = "") {
    notice.textContent = text;
    notice.className = kind;
    notice.hidden = !text;
  }

  function setImage(url, name) {
    request?.abort();
    request = output = null;
    image = url;
    byId("ai-image").src = url;
    byId("ai-name").textContent = name;
    byId("ai-image").hidden = byId("ai-tag").hidden = false;
    byId("ai-pick").hidden = true;
    message();
    update();
  }

  function render(data) {
    const {review, mismatch, scores, summary} = data;
    const warning = mismatch ? "Ảnh không khớp với dự đoán. Hãy kiểm tra lại ảnh đầu vào." :
      review ? "Chưa đủ cơ sở kết luận. Hãy thử ảnh một lá rõ nét, đủ sáng." : "";
    message(warning, "review");
    byId("ai-label").textContent = review ? "Cần kiểm tra lại" : scores[0].name;
    const bars = byId("ai-bars");
    bars.replaceChildren();
    bars.classList.toggle("caution", review);
    for (const {name, score} of scores) {
      const row = node("div", ""), meter = node("progress", "");
      meter.max = 100;
      meter.value = score;
      meter.setAttribute("aria-label", name);
      row.append(node("span", name), meter, node("b", format(score, 2) + "%"));
      bars.append(row);
    }
    const report = byId("ai-text");
    report.replaceChildren(node("p", summary || "Gemini tạm thời chưa có nhận xét. Bạn vẫn có thể xem điểm phân loại ở trên."));
    for (const [title, list] of [["Dấu hiệu quan sát được", data.observations], ["Khuyến nghị tham khảo", data.recommendations]]) {
      if (!list.length) continue;
      const ul = node("ul", "");
      ul.append(...list.map(item => node("li", item)));
      report.append(node("h3", title), ul);
    }
    if (data.warning) report.append(node("p", data.warning));
  }

  run.onclick = async () => {
    if (run.disabled) return;
    const current = new AbortController();
    request = current;
    const timer = setTimeout(() => current.abort(), 95000);
    message("Đang đối chiếu ảnh và lấy nhận xét. Bạn có thể tiếp tục xem M1–M7.", "waiting");
    update();
    try {
      const form = new FormData();
      const bytes = Uint8Array.from(atob(image.split(",")[1]), c => c.charCodeAt(0));
      form.append("image", new Blob([bytes], {type:"image/png"}), "leaf.png");
      const response = await fetch("/api/predict", {
        method:"POST", body:form, signal:current.signal, headers:{"X-AgriLeaf-AI":"consent"}
      });
      const data = await response.json();
      if (request !== current) return;
      if (!response.ok) return message(data.error || "Dịch vụ AI chưa sẵn sàng.", "review");
      render(data);
      output = data;
    } catch {
      if (request === current) message("Không nhận được kết quả AI. Vui lòng thử lại sau.", "review");
    } finally {
      clearTimeout(timer);
      if (request === current) {
        request = null;
        update();
      }
    }
  };
  byId("ai-pick").onclick = () => byId("file").click();
  message();
  return {
    setImage,
    sync(busy) { locked = busy; update(); },
    save() {
      if (!output) return;
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(output, null, 2)], {type:"application/json"}));
      a.download = "agrileaf-ai.json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    }
  };
})();
