// Учебные коэффициенты. Цены в тысячах рублей, время в часах.
const methods=[['PDR',12,4,9],['Локальный ремонт',9,8,7],['Ремонт с окраской',22,18,9],['Замена',46,12,10],['Полировка',3,2,7]];
const parts={D:'Дверь',H:'Капот',W:'Крыло',T:'Крышка багажника',B:'Задний бампер',F:'Передний бампер',L:'Фара',X:'Другое'};
const kinds={1:'Вмятина',2:'Царапина или потёртость',3:'Сложное повреждение',4:'Трещина'};
function decide(d){
 let reason='',allow=[],notes=[];
 if(!d.region)reason='Отметьте дефект на фото или выберите маску YOLO.';
 else if(!d.part||!d.kind)reason='Укажите деталь и вид повреждения.';
 else if(['X','L'].includes(d.part))reason='Для этой детали в справочнике нет правил. Нужен профильный специалист.';
 else if(!d.confirm)reason='Подтвердите признаки и допустимость сравнения после осмотра.';
 else if(d.kind==4||d.kind==3)reason='Трещины и сложные повреждения требуют отдельного заключения специалиста.';
 else if(d.paint==='unknown')reason='Неизвестно состояние покрытия. Уточните его при осмотре.';
 else if(d.severe&&!d.extra)reason='Модель оценила повреждение как сильное. Нужна дополнительная проверка.';
 else if(d.kind==1){
   allow=[1,2,3];
   if(['F','B'].includes(d.part))notes.push('В учебной модели для бампера PDR исключён.');
   else if(d.paint!=='intact')notes.push('Покрытие повреждено. Одного PDR недостаточно по условиям модели.');
   else if(!d.access)notes.push('Для PDR не подтверждены доступ и отсутствие ограничений.');
   else {allow.unshift(0);notes.push('Покрытие цело и доступ подтверждён. PDR участвует в сравнении.')}
 }else if(d.kind==2){
    allow=d.paint==='intact'?[4,1,2]:[1,2];
    notes.push(d.paint==='intact'?'Включена полировка для поверхностного следа.':'Полировка исключена из-за повреждения покрытия.');
 }
 const sum=d.w.reduce((a,b)=>a+b,0);
 if(!reason&&!sum)reason='Задайте хотя бы один положительный вес.';
 const rows=reason?[]:allow.map(i=>{
   let [name,c,t,q]=methods[i];
   const score=(d.w[0]*c/50+d.w[1]*t/24+d.w[2]*(1-q/10))/sum;
   return {i,name,c,t,q,score}
 }).sort((a,b)=>Math.abs(a.score-b.score)<1e-10?a.c-b.c:a.score-b.score);
 return {reason,notes,rows}
}
if(typeof module!=='undefined')module.exports={decide,parts,kinds,methods};

