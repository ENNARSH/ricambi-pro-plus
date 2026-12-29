/* Lightweight Canvas Bar Chart renderer (offline-safe) */

function renderBarChart(canvasId, labels, values, color = "#0075ff", suffix = "") {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const padL = 50, padR = 20, padT = 20, padB = 38;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const maxVal = Math.max(1, ...values);

  // Grid lines
  ctx.strokeStyle = "#eef0f3";
  ctx.fillStyle = "#636e72";
  ctx.font = "11px sans-serif";
  for (let i = 0; i <= 4; i++) {
    const y = padT + (chartH * i) / 4;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(w - padR, y);
    ctx.stroke();
    const valLabel = Math.round(maxVal * (1 - i / 4)) + suffix;
    ctx.fillText(valLabel, 6, y + 4);
  }

  if (!labels.length) return;
  const barGap = 14;
  const barW = Math.max(16, (chartW - barGap * (labels.length + 1)) / labels.length);

  labels.forEach((lbl, idx) => {
    const val = values[idx] || 0;
    const bh = (val / maxVal) * chartH;
    const x = padL + barGap + idx * (barW + barGap);
    const y = padT + chartH - bh;

    ctx.fillStyle = color;
    ctx.fillRect(x, y, barW, bh);

    ctx.fillStyle = "#2d3436";
    ctx.font = "bold 11px sans-serif";
    ctx.fillText(val + suffix, x + 2, Math.max(12, y - 5));

    ctx.fillStyle = "#636e72";
    ctx.font = "11px sans-serif";
    ctx.fillText(lbl.slice(0, 12), x, h - 14);
  });
}
