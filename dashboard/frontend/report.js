// End-of-day report: numbers from the API, optional AI-written summary.
{
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const REASON = { allergen: "حساسية", high_total: "مبلغ عالي", discount: "خصم كبير", inventory: "مخزون" };
  const kv = (k, v) => `<div class="kv"><span>${k}</span><b class="num">${v}</b></div>`;

  function render(r) {
    const o = r.orders, ap = r.approvals, al = r.allergen_checks;
    $("kpis").innerHTML = [
      [`${r.revenue_jod.toFixed(2)}`, "الإيراد (دينار)"],
      [o.served, "طلبات انخدمت"],
      [r.avg_minutes_to_ready == null ? "—" : r.avg_minutes_to_ready < 1 ? "أقل من 1" : r.avg_minutes_to_ready, "متوسط التجهيز (دقيقة)"],
      [al.caught, "حالات حساسية انكشفت"],
    ].map(([v, l]) => `<div><b>${esc(v)}</b><span>${l}</span></div>`).join("");

    const max = Math.max(1, ...r.top_items.map((i) => i.qty));
    $("top").innerHTML = r.top_items.map((i) =>
      `<li><span>${esc(i.name)}</span><i style="width:${(i.qty / max) * 100}%"></i><b class="num">${i.qty}</b></li>`).join("")
      || `<li class="muted">لسا ما في مبيعات.</li>`;

    $("orders").innerHTML = kv("كل الطلبات", o.total) + kv("انخدمت", o.served) + kv("انستلمت", o.picked_up)
      + kv("انرفضت", o.rejected) + kv("بانتظار الموافقة", o.waiting_approval)
      + kv("متوسط قيمة الطلب", r.avg_ticket_jod.toFixed(2) + " د.أ")
      + Object.entries(o.by_source).map(([k, v]) => kv("من " + esc(k), v)).join("");

    $("safety").innerHTML = kv("احتاجت موافقة بشرية", ap.total) + kv("انقبلت", ap.approved) + kv("انرفضت", ap.rejected)
      + kv("لسا بانتظار", ap.pending)
      + Object.entries(ap.by_reason).map(([k, v]) => kv("السبب: " + (REASON[k] || esc(k)), v)).join("")
      + kv("حساسية انمنعت", al.blocked);

    $("stock").innerHTML =
      `<p style="margin:0 0 6px"><b>نفد:</b></p><div class="chips">${r.stock_out.map((s) => `<span class="tag out">${esc(s)}</span>`).join("") || '<span class="muted">ولا صنف</span>'}</div>`
      + `<p style="margin:12px 0 6px"><b>قرب يخلص:</b></p><div class="chips">${r.stock_low.map((s) => `<span class="tag al">${esc(s.name)} (${s.left})</span>`).join("") || '<span class="muted">ولا صنف</span>'}</div>`;
  }

  async function load() {
    try { render(await Api.report()); }
    catch (e) { $("kpis").innerHTML = `<div><span>ما قدرنا نجيب التقرير: ${esc(e.message)}</span></div>`; }
  }

  $("gen").addEventListener("click", async () => {
    const b = $("gen"); b.disabled = true; b.textContent = "عم يكتب…";
    $("ai-text").className = "muted"; $("ai-text").textContent = "عم نجهّز الملخص…";
    try {
      const { report, summary } = await Api.reportSummary(true);
      render(report);
      $("ai-text").className = ""; $("ai-text").textContent = summary.text;
      $("ai-meta").textContent = summary.source === "ai"
        ? `كتبه الذكاء الاصطناعي (${summary.model}) · التكلفة التقريبية $${summary.estimated_cost_usd}`
        : "ملخص تلقائي من الأرقام (الذكاء الاصطناعي مش مفعّل: ما في مفتاح API على السيرفر).";
    } catch (e) {
      $("ai-text").textContent = "ما زبط: " + e.message;
    } finally { b.disabled = false; b.textContent = "اكتب الملخص من جديد"; }
  });
  $("print").addEventListener("click", () => window.print());
  load();
}
