let priceChart;
const $ = (id) => document.getElementById(id);
const money = (value) => Number(value).toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2});
$('todayLabel').textContent = new Date().toLocaleDateString(undefined, {month:'short', day:'numeric', year:'numeric'});

function setStatus(message, error=false){$('status').textContent=message;$('status').classList.toggle('error',error)}
function setText(id,value){$(id).textContent=value}
function updateChart(history){
  const labels=history.map(x=>x.date);
  const values=history.map(x=>x.close);
  const ctx=$('priceChart').getContext('2d');
  if(priceChart) priceChart.destroy();
  priceChart=new Chart(ctx,{type:'line',data:{labels,datasets:[{label:'Closing price',data:values,borderColor:'#7165eb',backgroundColor:'rgba(113,101,235,.10)',fill:true,tension:.28,pointRadius:0,pointHoverRadius:4,borderWidth:2}]},options:{responsive:true,maintainAspectRatio:false,interaction:{intersect:false,mode:'index'},plugins:{legend:{display:false},tooltip:{backgroundColor:'#171b2c',padding:10,displayColors:false}},scales:{x:{grid:{display:false},ticks:{color:'#9aa3b3',maxTicksLimit:6,font:{size:9}}},y:{grid:{color:'rgba(150,160,180,.13)'},ticks:{color:'#9aa3b3',font:{size:9},callback:v=>Number(v).toFixed(0)}}}}});
  if(labels.length) setText('chartDateRange',`${labels[0]} — ${labels[labels.length-1]}`);
}
function updateSentiment(s){
  const p=s.percentages;
  [['positive',p.positive],['neutral',p.neutral],['negative',p.negative]].forEach(([key,val])=>{setText(key+'Pct',val+'%');$(key+'Bar').style.width=val+'%'});
  setText('averageScore',Number(s.average_score).toFixed(2));setText('overallTone',s.overall);
  const deg=Math.max(0,Math.min(100,(s.average_score+1)*50))*3.6;
  $('scoreRing').style.background=`conic-gradient(#7165eb ${deg}deg, #e9e7f7 ${deg}deg)`;
  setText('newsSource',s.source);setText('newsCount',`${s.items.length} headlines`);
  $('newsList').innerHTML='';
  s.items.forEach(item=>{
    const row=document.createElement('div');row.className='news-item';
    const left=document.createElement('div');const title=document.createElement('div');title.className='news-title';title.textContent=item.title;const source=document.createElement('div');source.className='news-source';source.textContent=`${item.source} · score ${item.score}`;left.append(title,source);
    const pill=document.createElement('span');pill.className='pill '+item.sentiment.toLowerCase();pill.textContent=item.sentiment;row.append(left,pill);$('newsList').append(row);
  });
}
async function analyze(ticker,period){
  setStatus(`Analyzing ${ticker}… fetching price history, training the model and scoring headlines.`);
  $('analyzeBtn').disabled=true;$('analyzeBtn').textContent='Working…';
  try{
    const response=await fetch(`/api/analyze?ticker=${encodeURIComponent(ticker)}&period=${encodeURIComponent(period)}`);
    const data=await response.json();if(!response.ok)throw new Error(data.error||'Could not analyze this ticker.');
    setText('companyTitle',`${data.ticker} overview`);setText('sourceLabel',data.market_source);setText('latestPrice',money(data.last_close));
    setText('dailyChange',`Daily change ${data.daily_change_pct>=0?'+':''}${data.daily_change_pct.toFixed(2)}%`);
    setText('predictedPrice',money(data.predicted_price));setText('predictedChange',`${data.predicted_change_pct>=0?'+':''}${data.predicted_change_pct.toFixed(2)}% estimated change`);
    setText('predictionBig',money(data.predicted_price));setText('predictionBadge',`${data.predicted_change_pct>=0?'▲':'▼'} ${Math.abs(data.predicted_change_pct).toFixed(2)}% model estimate`);
    $('predictionBadge').classList.toggle('down',data.predicted_change_pct<0);
    setText('accuracy',data.metrics.direction_accuracy===null?'—':`${data.metrics.direction_accuracy.toFixed(1)}%`);
    setText('maeValue',data.metrics.mae===null?'—':data.metrics.mae.toFixed(4));setText('rmseValue',data.metrics.rmse===null?'—':data.metrics.rmse.toFixed(4));
    setText('overallSentiment',data.sentiment.overall);setText('sentimentScore',`Compound score ${data.sentiment.average_score}`);
    updateChart(data.history);updateSentiment(data.sentiment);
    setStatus(`Analysis complete · ${data.last_updated} · ${data.market_source}. ${data.currency_note}`);
  }catch(err){setStatus(err.message,true)}finally{$('analyzeBtn').disabled=false;$('analyzeBtn').innerHTML='Analyze <span>↗</span>'}
}
$('searchForm').addEventListener('submit',e=>{e.preventDefault();const ticker=$('tickerInput').value.trim().toUpperCase();if(ticker)analyze(ticker,$('periodSelect').value)});
document.querySelectorAll('[data-ticker]').forEach(btn=>btn.addEventListener('click',()=>{$('tickerInput').value=btn.dataset.ticker;analyze(btn.dataset.ticker,$('periodSelect').value)}));
$('themeToggle').addEventListener('click',()=>document.body.classList.toggle('dark'));
analyze('AAPL','6mo');
