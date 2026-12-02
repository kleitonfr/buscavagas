// Imprime um HTML em PDF A4 com o Chromium (Playwright já instalado no ambiente).
// Uso: node scripts/pdf.js pagina.html saida.pdf
const { chromium } = require('playwright');

(async () => {
  const [pagina, saida] = process.argv.slice(2);
  const navegador = await chromium.launch();
  const aba = await navegador.newPage();
  await aba.goto('file://' + require('path').resolve(pagina));
  await aba.pdf({ path: saida, format: 'A4', printBackground: true, preferCSSPageSize: true });
  await navegador.close();
})().catch((erro) => { console.error(String(erro)); process.exit(1); });
