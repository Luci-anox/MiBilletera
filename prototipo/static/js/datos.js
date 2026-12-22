// Datos de ejemplo del prototipo (hoy ficticio: 15/01/2027). Solo para maquetar.
const HOY = new Date(2027,0,15);
const CUENTAS = [
 {nombre:'Efectivo',tipo:'efectivo',saldo:20000,disp:true},
 {nombre:'Débito',tipo:'débito',saldo:150000,disp:true},
 {nombre:'Ahorro',tipo:'ahorro',saldo:80000,disp:false}];
const CATEGORIAS = {
 gasto:[['Almuerzo','#e07a5f'],['Mercadería','#81b29a'],['Transporte','#3d5a80'],['Aseo del hogar','#98c1d9'],['Aseo personal','#b5a3d6'],['Arriendo','#5c677d'],['Trabajo','#8d99ae'],['Mensualidades y suscripciones','#f2cc8f'],['Antojos y snacks','#ee9b00'],['Salidas','#ca6702'],['Ropa','#9b2226'],['Viajes','#0a9396'],['Varios','#adb5bd']],
 ingreso:[['Junaeb','#2e8b57'],['Beca arriendo','#52b788'],['Trabajo','#74c69d'],['Familia y regalos','#95d5b2'],['Otros ingresos','#b7e4c7']]};
const MOVS = [
 ['2027-01-15','gasto',2350,'Almuerzo','Débito',''],
 ['2027-01-14','gasto',4200,'Antojos y snacks','Efectivo','Completo'],
 ['2027-01-14','gasto',18900,'Mercadería','Débito','Feria y supermercado'],
 ['2027-01-12','ingreso',48000,'Junaeb','Débito',''],
 ['2027-01-10','gasto',5990,'Mensualidades y suscripciones','Débito','Spotify'],
 ['2027-01-08','gasto',6500,'Transporte','Débito','Carga tarjeta'],
 ['2027-01-05','ingreso',90000,'Beca arriendo','Débito',''],
 ['2027-01-05','gasto',90000,'Arriendo','Débito',''],
 ['2027-01-03','gasto',12000,'Salidas','Efectivo','Cumpleaños'],
 ['2027-01-02','ingreso',20000,'Familia y regalos','Efectivo',''],
 ['2027-01-11','transferencia',10000,'','Débito','Ahorro del mes','Ahorro',false,'Viaje de verano'],
 ['2027-01-13','ajuste',2500,'','Débito','Diferencia con el banco','',true]].map(a=>({fecha:a[0],tipo:a[1],monto:a[2],cat:a[3],cuenta:a[4],nota:a[5],destino:a[6]||'',meta:a[8]||'',neg:!!a[7],
  nat:['Arriendo','Beca arriendo','Junaeb','Mensualidades y suscripciones'].includes(a[3])?'fijo':'variable'}));
const SIN_GASTOS = ['2027-01-04'];
const PENDIENTES = [{nombre:'Internet',dia:'20/01/2027',monto:20000},{nombre:'Gimnasio',dia:'25/01/2027',monto:10000}];
const METAS = [['Viaje de verano',300000,'2027-12-15'],['Notebook nuevo',600000,'']];
const RECURRENTES = [
 {nombre:'Internet',tipo:'gasto',monto:20000,cuenta:'Débito',cat:'Mensualidades y suscripciones',frec:'mensual',prox:'2027-01-20',dia:20,nat:'fijo',susc:true,activo:true},
 {nombre:'Gimnasio',tipo:'gasto',monto:10000,cuenta:'Débito',cat:'Mensualidades y suscripciones',frec:'mensual',prox:'2027-01-25',dia:25,nat:'fijo',susc:true,activo:true},
 {nombre:'Spotify',tipo:'gasto',monto:5990,cuenta:'Débito',cat:'Mensualidades y suscripciones',frec:'mensual',prox:'2027-02-10',dia:10,nat:'fijo',susc:true,activo:true},
 {nombre:'Arriendo',tipo:'gasto',monto:90000,cuenta:'Débito',cat:'Arriendo',frec:'mensual',prox:'2027-02-05',dia:5,nat:'fijo',susc:false,activo:true},
 {nombre:'Beca arriendo',tipo:'ingreso',monto:90000,cuenta:'Débito',cat:'Beca arriendo',frec:'mensual',prox:'2027-02-05',dia:5,nat:'fijo',susc:false,activo:true},
 {nombre:'Junaeb',tipo:'ingreso',monto:48000,cuenta:'Débito',cat:'Junaeb',frec:'mensual',prox:'2027-02-12',dia:12,nat:'fijo',susc:false,activo:true}];
const NECESIDAD = ['Almuerzo','Mercadería','Transporte','Aseo del hogar','Aseo personal','Arriendo','Trabajo'];
const ETIQUETAS = [['cumpleaños',false],['trabajo extra',false],['regalo',true]];
const RESPALDOS = [['respaldo_2027-01-08.sqlite3','2027-01-08','152 KB'],['respaldo_2027-01-01.sqlite3','2027-01-01','96 KB']];
