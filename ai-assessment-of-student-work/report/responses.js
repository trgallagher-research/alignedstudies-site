// Shows the models' responses, one model at a time.
fetch('responses.json').then(r=>r.json()).then(all=>{
  const $=i=>document.getElementById(i),m=$('rm'),j=$('rj'),b=$('rb');
  [...new Set(all.map(r=>r.model))].forEach(n=>m.add(new Option(n,n)));
  const draw=()=>{
    const of=all.filter(r=>r.model===m.value);
    const rows=of.filter(r=>!j.value||(j.value==='match'?r.judged===r.label:j.value==='miss'?r.judged!==r.label:r.judged===j.value));
    $('rn').textContent=`${rows.length} of ${of.length} responses`;
    b.replaceChildren(...rows.map(r=>{
      const tr=document.createElement('tr');
      [r.piece,`${r.subject}, ${r.year}: ${r.task}`,r.label,r.judged,r.reason].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});
      return tr}))};
  m.onchange=j.onchange=draw;draw()});
