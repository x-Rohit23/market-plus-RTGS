const root = document.documentElement;
const savedTheme = localStorage.getItem('marketplus-theme');
if (savedTheme) root.dataset.theme = savedTheme;
const themeToggle = document.getElementById('themeToggle');
if (themeToggle) themeToggle.addEventListener('click', () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('marketplus-theme', root.dataset.theme);
});
const menuButton = document.getElementById('menuButton');
const sidebar = document.getElementById('sidebar');
if (menuButton && sidebar) menuButton.addEventListener('click', () => sidebar.classList.toggle('open'));

function drawDoughnut(canvasId, data) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !data || !data.values || data.values.length === 0) return;
  const ctx = canvas.getContext('2d');
  const ratio = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.max(280, rect.width || 280) * ratio;
  canvas.height = 260 * ratio;
  ctx.scale(ratio, ratio);
  const width = canvas.width / ratio;
  const height = canvas.height / ratio;
  const centerX = width / 2;
  const centerY = height / 2;
  const radius = Math.min(width, height) * 0.32;
  const total = data.values.reduce((sum, value) => sum + value, 0);
  const colors = ['#635bff', '#20b486', '#f59e62', '#ef6b6b', '#3aa9db'];
  let angle = -Math.PI / 2;
  data.values.forEach((value, index) => {
    const slice = total ? (value / total) * Math.PI * 2 : 0;
    ctx.beginPath();
    ctx.moveTo(centerX, centerY);
    ctx.arc(centerX, centerY, radius, angle, angle + slice);
    ctx.closePath();
    ctx.fillStyle = colors[index % colors.length];
    ctx.fill();
    angle += slice;
  });
  ctx.beginPath();
  ctx.arc(centerX, centerY, radius * 0.58, 0, Math.PI * 2);
  ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--surface') || '#fff';
  ctx.fill();
  ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--text') || '#172033';
  ctx.textAlign = 'center';
  ctx.font = '700 22px DM Sans';
  ctx.fillText(String(total), centerX, centerY + 8);
  data.labels.forEach((label, index) => {
    ctx.fillStyle = colors[index % colors.length];
    ctx.fillRect(centerX - 62, height - 28 + index * 18, 8, 8);
    ctx.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--muted') || '#7b8498';
    ctx.textAlign = 'left';
    ctx.font = '12px DM Sans';
    ctx.fillText(`${label}: ${data.values[index]}`, centerX - 48, height - 20 + index * 18);
  });
}

window.addEventListener('DOMContentLoaded', () => {
  if (window.marketPlusChart) drawDoughnut('usageChart', window.marketPlusChart);
  if (window.marketPlusAnalytics) drawDoughnut('analyticsChart', window.marketPlusAnalytics);
});
window.addEventListener('resize', () => {
  if (window.marketPlusChart) drawDoughnut('usageChart', window.marketPlusChart);
  if (window.marketPlusAnalytics) drawDoughnut('analyticsChart', window.marketPlusAnalytics);
});
