// Página de confirmar (#c=), cambiar (#g=) y darse de baja (#b=).
import { REGIONES, PAISES, MODALIDADES, TEMAS } from './opciones.js';
import { COLOR, FUENTES, SERIF, SANS } from '../boletin/marca.mjs'; // letras y colores de la marca: la única copia
const DATOS = JSON.stringify({ R: Object.keys(REGIONES), P: [...PAISES].sort((a, b) => a.localeCompare(b, 'es')), M: MODALIDADES, T: TEMAS });
const HTML = `<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Tu suscripción · Empleos con Impacto LATAM</title>
<style>${FUENTES}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:${COLOR.papel};color:${COLOR.navy};font:17px/1.55 ${SANS}}main{max-width:580px;margin:0 auto;padding:26px 18px 60px}header{font:600 33px/1.05 ${SERIF};letter-spacing:-.5px;text-align:center;border-bottom:3px solid;padding:6px 0 14px}header a{color:inherit;text-decoration:none}header em{font-weight:400}header small{display:block;font:400 12px ${SANS};letter-spacing:3px;color:${COLOR.verde};padding-top:7px}.linea{border-top:1px solid;margin-top:4px}h1{font:600 30px/1.2 ${SERIF};margin:28px 0 10px}fieldset{border:0;padding:0;margin:0 0 18px}legend{font:600 18px ${SERIF};padding:0;margin-bottom:8px}label{display:inline-block;margin:0 16px 6px 0}button{font:inherit;font-weight:600;background:${COLOR.navy};color:${COLOR.blanco};border:0;border-radius:3px;padding:12px 20px;cursor:pointer}button:disabled{opacity:.6}details{margin-bottom:8px}summary{cursor:pointer}:focus-visible{outline:2px solid ${COLOR.verde};outline-offset:2px}a{color:${COLOR.verde}}</style></head>
<body><main><header><a href="https://empleosconimpacto.com">Empleos <em>con</em> Impacto <small>LATAM</small></a></header><div class="linea"></div>
<h1 id="h" tabindex="-1">Un momento</h1><div id="m" aria-live="polite"></div><form id="f" hidden></form></main>
<script>
const D=${DATOS},$=i=>document.getElementById(i),[k,...r]=location.hash.slice(1).split('='),t=r.join('=');
history.replaceState(null,'',location.pathname);
const di=(h,m)=>{$('h').textContent=h;$('m').textContent=m||''};
const fallo=e=>{$('f').hidden=true;e==='enlace'?di('Este enlace ya no sirve','Puede haber vencido. Suscríbete de nuevo en empleosconimpacto.com.'):e==='sin-suscripcion'?di('No encontramos tu suscripción','Si quieres recibir vacantes, suscríbete en empleosconimpacto.com.'):di('Algo falló','Vuelve a abrir el enlace del correo en unos minutos.')};
const pide=async(ruta,b)=>{try{const x=await fetch(ruta,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({t,...b})});return await x.json()}catch{return{error:'red'}}};
const casillas=(n,tit,l,tipo='checkbox')=>'<fieldset><legend>'+tit+'</legend>'+l.map(x=>{const[v,s]=Array.isArray(x)?x:[x,x];return'<label><input type="'+tipo+'" name="'+n+'" value="'+v+'"> '+s+'</label>'}).join('')+'</fieldset>';
const marcados=n=>[...document.querySelectorAll('[name='+n+']:checked')].map(x=>x.value);
const envia=fn=>{$('f').hidden=false;$('f').onsubmit=async e=>{e.preventDefault();const b=$('f').querySelector('button');b.disabled=true;await fn();b.disabled=false;$('h').focus()}};
(async()=>{
 if(k==='c'){di('Confirma tu suscripción','Con este paso empiezas a recibir vacantes.');$('f').innerHTML='<br><button>Confirmar</button>';
  envia(async()=>{const x=await pide('/confirmar');if(x.error)return fallo(x.error);$('f').hidden=true;di('Listo, quedó confirmada','Vas a recibir: '+x.resumen+'.')})}
 else if(k==='g'){const x=await pide('/ver');if(x.error)return fallo(x.error);di('Cambia lo que recibes','');
  $('f').innerHTML=casillas('regiones','¿Dónde? (nada marcado: toda LATAM)',D.R)+'<details'+(x.p.paises.length?' open':'')+'><summary>Elegir países</summary>'+casillas('paises','',D.P)+'</details>'+casillas('modalidades','¿Qué modalidad? (nada marcado: todas)',D.M)+casillas('temas','¿Qué temas? (nada marcado: todos)',D.T)+casillas('frecuencia','Frecuencia',[['diaria','Diario'],['semanal','Cada lunes']],'radio')+'<button>Guardar</button>';
  for(const[n,v]of Object.entries(x.p))for(const e of document.querySelectorAll('[name='+n+']'))e.checked=[].concat(v).includes(e.value);
  envia(async()=>{const y=await pide('/cambiar',{p:{regiones:marcados('regiones'),paises:marcados('paises'),modalidades:marcados('modalidades'),temas:marcados('temas'),frecuencia:marcados('frecuencia')[0]}});if(y.error)return fallo(y.error);$('f').hidden=true;di('Cambios guardados','Vas a recibir: '+y.resumen+'.')})}
 else if(k==='b'){di('¿Quieres dejar de recibir vacantes?','Si quieres, cuéntanos por qué. No es obligatorio.');
  $('f').innerHTML='<br>'+casillas('motivo','',[['trabajo','Encontré trabajo'],['muchos','Son muchos correos'],['no-calzan','No calzan con lo que busco'],['otro','Otro motivo']],'radio')+'<button>Darme de baja</button>';
  envia(async()=>{const m=marcados('motivo')[0],x=await pide('/baja',{motivo:m});if(x.error)return fallo(x.error);$('f').hidden=true;m==='trabajo'?di('¡Felicitaciones por el trabajo!','Ya no recibirás más correos.'):di('Listo, te dimos de baja','Ya no recibirás más correos.')})}
 else fallo('enlace');
})();
</script></body></html>`;
export const pagina = () => new Response(HTML, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'referrer-policy': 'no-referrer', 'x-frame-options': 'DENY', 'x-content-type-options': 'nosniff',
  'content-security-policy': "default-src 'none'; style-src 'unsafe-inline'; font-src https://empleosconimpacto.com; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" } });
