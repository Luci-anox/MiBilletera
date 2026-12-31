const $$ = (n)=>String(Math.abs(Math.round(n))).replace(/\B(?=(\d{3})+(?!\d))/g,'.');
const peso = (n,signo)=>(n<0?'−':(signo&&n>0?'+':''))+'$'+$$(n);
const fmtFecha = (iso)=>iso.split('-').reverse().join('/');
const descMov=(m)=>m.tipo==='transferencia'?'Transferencia':m.tipo==='ajuste'?'Ajuste de saldo':m.cat;
const montoMov=(m)=>m.tipo==='gasto'||(m.tipo==='ajuste'&&m.neg)?-m.monto:m.monto;
const colorCat = (n)=>{for(const t in CATEGORIAS){const c=CATEGORIAS[t].find(x=>x[0]===n);if(c)return c[1]}return '#adb5bd'};
const PAGINAS = [['inicio','Inicio'],['registro','Registrar día'],['movimientos','Movimientos'],['calendario','Calendario'],['cuentas','Cuentas'],['anual','Resumen anual'],['planificado','Planificado'],['metas','Metas'],['reparto','50/30/20'],['categorias','Categorías'],['respaldos','Respaldos']];
const HECHAS = ['inicio', 'registro', 'cuentas', 'categorias', 'movimientos', 'calendario', 'anual', 'planificado', 'metas', 'reparto', 'respaldos'];
const cssVar = (n)=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const ICONOS = {"wallet": "<path d=\"M3 7a2 2 0 0 1 2-2h13v3\"/><rect x=\"3\" y=\"7\" width=\"18\" height=\"13\" rx=\"2\"/><path d=\"M16 13.5h2\"/>", "calendar": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M3 10h18M8 3v4M16 3v4\"/>", "up": "<path d=\"M7 17 17 7M8 7h9v9\"/>", "down": "<path d=\"M7 7l10 10M17 8v9H8\"/>", "pie": "<path d=\"M12 3v9h9a9 9 0 1 1-9-9z\"/><path d=\"M15 3.5A9 9 0 0 1 20.5 9H15z\"/>", "card": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"M3 10h18M7 15h4\"/>", "clock": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/>", "swap": "<path d=\"M4 8h14l-3-3M20 16H6l3 3\"/>", "repeat": "<path d=\"M17 2l3 3-3 3M4 11V9a4 4 0 0 1 4-4h12M7 22l-3-3 3-3M20 13v2a4 4 0 0 1-4 4H4\"/>", "bars": "<path d=\"M5 20V10M12 20V4M19 20v-7\"/>", "trend": "<path d=\"M3 17l6-6 4 4 8-8M15 7h6v6\"/>", "tag": "<path d=\"M3 12V4h8l10 10-8 8z\"/><circle cx=\"7.5\" cy=\"8.5\" r=\"1.2\"/>", "shield": "<path d=\"M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z\"/>", "folder": "<path d=\"M3 6a2 2 0 0 1 2-2h4l2 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z\"/>", "list": "<path d=\"M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01\"/>"};
function iconos(){document.querySelectorAll('[data-ico]').forEach(e=>{e.innerHTML=`<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONOS[e.dataset.ico]||''}</svg>`})}
function nav(actual){
 document.getElementById('nav').innerHTML=`<nav class="navbar navbar-expand-xl"><div class="container-xl">
 <a class="navbar-brand" href="/"><img src="/static/img/logo.png" alt="">Mi Billetera</a>
 <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#menuPrincipal" aria-controls="menuPrincipal" aria-expanded="false" aria-label="Abrir menú"><span class="navbar-toggler-icon"></span></button>
 <div class="collapse navbar-collapse" id="menuPrincipal"><ul class="navbar-nav ms-xl-auto">`+PAGINAS.map(([id,t])=>`<li class="nav-item"><a class="nav-link ${id===actual?'active':''} ${HECHAS.includes(id)?'':'pend'}" href="/${id}/">${t}</a></li>`).join('')+`</ul></div></div></nav>`;
 iconos();
}
if(typeof Chart!=='undefined'){Chart.defaults.color=cssVar('--color-text-secondary');Chart.defaults.borderColor=cssVar('--color-border');Chart.defaults.font.family=cssVar('--bs-font-sans-serif')}
