/* 《雨烬》粉丝专属电影分享海报实时生成器（Canvas 900×1200 高清 PNG） */

window.YUJIN_POSTER = (function () {
  const imageCache = new Map();

  function loadImage(src) {
    if (imageCache.has(src)) return Promise.resolve(imageCache.get(src));
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => {
        imageCache.set(src, img);
        resolve(img);
      };
      img.onerror = reject;
      img.src = src;
    });
  }

  function wrapLines(ctx, text, maxWidth) {
    const chars = Array.from(text || "");
    const lines = [];
    let current = "";
    for (const ch of chars) {
      const next = current + ch;
      if (ctx.measureText(next).width > maxWidth && current) {
        lines.push(current);
        current = ch;
      } else {
        current = next;
      }
    }
    if (current) lines.push(current);
    return lines.slice(0, 3);
  }

  async function render(canvas, { bgSrc, quote, label, nickname }) {
    if (!canvas) return;
    const w = 900;
    const h = 1200;
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");

    // 底层墨黑
    ctx.fillStyle = "#06090D";
    ctx.fillRect(0, 0, w, h);

    try {
      const img = await loadImage(bgSrc);
      // 保持比例居中裁剪铺满上部与背景
      const ir = img.width / img.height;
      const tr = w / h;
      let sx = 0, sy = 0, sw = img.width, sh = img.height;
      if (ir > tr) {
        sw = img.height * tr;
        sx = (img.width - sw) * 0.56;
      } else {
        sh = img.width / tr;
        sy = (img.height - sh) * 0.35;
      }
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, w, h);
    } catch (_) {}

    // 电影海报渐变暗角遮罩
    const gTop = ctx.createLinearGradient(0, 0, 0, 340);
    gTop.addColorStop(0, "rgba(6, 9, 13, 0.78)");
    gTop.addColorStop(1, "rgba(6, 9, 13, 0)");
    ctx.fillStyle = gTop;
    ctx.fillRect(0, 0, w, 340);

    const gBot = ctx.createLinearGradient(0, h * 0.42, 0, h);
    gBot.addColorStop(0, "rgba(6, 9, 13, 0)");
    gBot.addColorStop(0.55, "rgba(6, 9, 13, 0.84)");
    gBot.addColorStop(1, "rgba(6, 9, 13, 0.98)");
    ctx.fillStyle = gBot;
    ctx.fillRect(0, h * 0.42, w, h * 0.58);

    // 极细内框发丝线
    ctx.strokeStyle = "rgba(220, 234, 248, 0.16)";
    ctx.lineWidth = 1;
    ctx.strokeRect(36, 36, w - 72, h - 72);

    // 顶部档案眉标
    ctx.fillStyle = "#6CC4F0";
    ctx.font = '500 18px "JetBrains Mono", Consolas, monospace';
    ctx.fillText("EP.01  ·  S2A 便利店事件档案", 68, 86);

    ctx.fillStyle = "rgba(240, 244, 248, 0.72)";
    ctx.textAlign = "right";
    ctx.font = '400 17px "JetBrains Mono", Consolas, monospace';
    ctx.fillText(label || "03:26  ·  1924×1080", w - 68, 86);
    ctx.textAlign = "left";

    // 主标题衬线大字
    ctx.fillStyle = "#F4F7FA";
    ctx.font = '700 156px "Noto Serif SC", "Songti SC", "STSong", "SimSun", Georgia, serif';
    ctx.fillText("雨 烬", 64, 836);

    // 极细强调分割线
    ctx.fillStyle = "#6CC4F0";
    ctx.fillRect(68, 874, 56, 2);
    ctx.fillStyle = "rgba(220, 234, 248, 0.16)";
    ctx.fillRect(136, 874, w - 204, 1);

    // 精选台词
    ctx.fillStyle = "rgba(232, 240, 248, 0.92)";
    ctx.font = '400 28px "Noto Serif SC", "Songti SC", "STSong", Georgia, serif';
    const lines = wrapLines(ctx, quote || "“这雨连下好几天了，到底什么时候才停。”", w - 136);
    lines.forEach((line, i) => {
      ctx.fillText(line, 68, 932 + i * 44);
    });

    // 底部元数据与粉丝署名
    ctx.fillStyle = "rgba(167, 180, 194, 0.76)";
    ctx.font = '400 18px "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif';
    const footLeft = nickname && nickname.trim()
      ? `观众「${nickname.trim().slice(0, 16)}」· 二刷留念`
      : "白宥默（未淋雨） · 姜彩杉（已淋雨）";
    ctx.fillText(footLeft, 68, 1118);

    ctx.textAlign = "right";
    ctx.fillStyle = "rgba(108, 196, 240, 0.85)";
    ctx.font = '400 16px "JetBrains Mono", Consolas, monospace';
    ctx.fillText("本片纯属虚构 · 持续更新设定", w - 68, 1118);
    ctx.textAlign = "left";
  }

  return { render };
})();
