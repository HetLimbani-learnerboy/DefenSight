import {useEffect,useRef,useState} from "react";
import Globe from "./Globe";
import {roads,roadLabel} from "./roads";
import {impact} from "./impact";

const models={"openai.gpt-oss-120b-1:0":"GPT-OSS 120B","us.amazon.nova-pro-v1:0":"Nova Pro","deepseek.v3.2":"DeepSeek V3.2"};
const offline="Local forecast only · No verified AI draft. WH-B arrives 12 hours too late. Priority clearance gives WH-C six hours of margin versus two with routine clearance.";
type Recognition={start():void;abort():void;onresult:(e:{results:{transcript:string}[][]})=>void;onerror:()=>void;onend:()=>void};
const browser=window as Window & {SpeechRecognition?:new()=>Recognition;webkitSpeechRecognition?:new()=>Recognition};
const Speech=browser.SpeechRecognition ?? browser.webkitSpeechRecognition;

export default function Crisis({exit}:{exit:()=>void}){
  const [eta,choose]=useState(12);
  const [hour,seek]=useState(0);
  const [approved,approve]=useState(false);
  const [playing,play]=useState(false);
  const [speed,rate]=useState(1);
  const [model,select]=useState(Object.keys(models)[0]);
  const [advice,answer]=useState("");
  const [busy,pending]=useState(false);
  const [query,type]=useState("");
  const [reply,say]=useState("");
  const [listening,listen]=useState(false);
  const mic=useRef<Recognition|null>(null);
  const request=useRef<AbortController|null>(null);
  const now=impact(hour,eta), after=impact(24,eta), before=impact(24,30);
  const status=!approved?"Awaiting approval":hour>=24?"Exercise complete":now.delivered?"Delivered":"In transit";

  async function ask(question="",id=model){
    request.current?.abort();
    const controller=new AbortController();
    request.current=controller;
    const timer=setTimeout(()=>controller.abort(),22000);
    pending(true);
    if(!question) answer("");
    try {
      if(!["localhost","127.0.0.1"].includes(location.hostname)) throw Error();
      const res=await fetch("http://127.0.0.1:8011/scenario",{method:"POST",signal:controller.signal,
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({action:"recovery",depot:"WH-C",days:1,usage:27,capacity:60,model:id,question})});
      if(!res.ok) throw Error();
      const data=await res.json();
      if(!data.text) throw Error();
      if(request.current===controller) (question?say:answer)(data.text.split("**").join(""));
    } catch {
      if(request.current===controller) (question?say:answer)(question?"AI unavailable. Try a timeline command or retry locally.":offline);
    } finally {
      clearTimeout(timer);
      if(request.current===controller) pending(false);
    }
  }
  useEffect(()=>{
    const start=setTimeout(()=>void ask(),0);
    return ()=>{clearTimeout(start);request.current?.abort();mic.current?.abort();};
  },[]);
  useEffect(()=>{
    if(!playing || !approved) return;
    const timer=setInterval(()=>seek(h=>Math.min(24,Math.round((h+.05*speed)*100)/100)),50);
    return ()=>clearInterval(timer);
  },[playing,speed,approved]);
  useEffect(()=>{if(hour===24) play(false);},[hour]);

  function command(value:string){
    const q=value.trim().slice(0,400);
    if(!q) return;
    type(q);
    const cmd=q.toLowerCase().replace(/[.!?]+$/,"");
    const jump=cmd.match(/^(?:go to|jump to|show) (?:hour )?(\d{1,2})$/);
    if(cmd==="pause"){play(false);say("Paused.");}
    else if(cmd==="resume" || cmd==="play" || jump){
      if(!approved) return say("Approve a convoy first.");
      if(jump){play(false);seek(Math.min(24,Number(jump[1])));}
      else {if(hour===24) seek(0);play(true);}
      say("Timeline updated.");
    } else if(!approved && /^(select |choose )?(priority|routine)$/.test(cmd)){
      choose(cmd.endsWith("routine")?16:12);say("Plan selected. Confirm dispatch below.");
    } else {
      say("");
      void ask("Hour "+hour.toFixed(1)+", "+status+", selected ETA hour "+eta+". "+q.slice(0,325));
    }
  }
  function dictate(){
    if(!Speech) return;
    try{
      const speech=new Speech();
      mic.current=speech;
      speech.onresult=e=>command(e.results[0][0].transcript);
      speech.onerror=()=>say("Speech unavailable. Type your command instead.");
      speech.onend=()=>listen(false);
      speech.start();listen(true);
    }catch{listen(false);say("Microphone unavailable.");}
  }
  const rows=[
    ["Arrival","30 h",eta+" h"],["Stockout margin","−12 h","+"+after.margin+" h"],
    ["Kits left",before.stock,after.stock],["Unmet kits",before.unmet,after.unmet],
  ];
  function download(){
    const text=["DefenSight | Fictional winter drill","North shelter · WH-B closed by snow",
      status+" at hour "+hour.toFixed(1),"WH-C · 2 × 30 kits · "+now.delivered+" delivered",
      "Hour 24 projection | WH-B | WH-C",...rows.map(row=>row.join(" | ")),
      advice===offline?"Local forecast":model+" draft",advice].join("\n");
    const url=URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));
    const a=document.createElement("a");a.href=url;a.download="north-shelter-incident.txt";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  return <>
    <header><button className="action" onClick={exit}>Exit demo</button>
      <strong>North shelter · Crisis drill</strong>
      <button className="action" onClick={download}>Report ↓</button></header>
    <section className="sim-stage">
      <Globe road={roads["WH-C"]} depot="WH-C" snow closure={roads["WH-B"]}
        dispatched={approved} progress={Math.min(1,hour/eta)}/>
      <div className="crisis-banner">{!approved ? "WH-B closed · Stockout in 18 h" : now.delivered ? "60 kits delivered · Shortage prevented" : "WH-C convoy · "+(eta-hour).toFixed(1)+" h to arrival"}</div>
      <div className="sim-credit">OSRM · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a> · Simulated snow</div>
    </section>
    <aside className="crisis">
      <div className="caption cyan">Fictional drill · {status}</div>
      <h1>Snowstorm detour</h1>
      <div className="sim-alert">WH-B closed · {roadLabel(roads["WH-B"])} normally. Earliest arrival at hour 30.</div>
      <p>20 kits at start · Continuous use of 20 every 18 hours. Without relief, stock runs out at <b>hour 18</b>.</p>
      <b>WH-C · {roadLabel(roads["WH-C"])} normally</b>
      <p>Two trucks carry 30 kits each. WH-C keeps its last 30 in reserve. ETAs include winter delays.</p>
      <div className="sim-depots">{[12,16].map(t=><button key={t} disabled={approved && eta!==t} aria-pressed={eta===t} onClick={()=>choose(t)}>
        <b>{t===12?"Priority ★":"Routine"} · {t} h</b><small>{18-t} h safety margin</small></button>)}</div>
      {!approved?<button className="action primary crisis-launch" onClick={()=>{approve(true);play(true);}}>Approve & dispatch · {eta} h</button>:
        <button className="action crisis-launch" onClick={()=>{play(false);seek(0);approve(false);say("");}}>Reset drill</button>}
      <strong>Hour 24 · {hour===24?"Outcome":"Forecast"}</strong>
      <table><thead><tr><th>Impact</th><th>Blocked</th><th>Detour</th></tr></thead>
        <tbody>{rows.map(r=><tr key={r[0]}>{r.map((c,i)=><td key={i}>{c}</td>)}</tr>)}</tbody></table>
      <small>50-kit reserve target · Whole kits, rounded down for stock and up for unmet demand.</small>
      <h2>Recovery advisor</h2>
      <select className="action" aria-label="Recovery model" value={model} disabled={busy||listening}
        onChange={e=>{select(e.target.value);say("");void ask("",e.target.value);}}>
        {Object.entries(models).map(([id,name])=><option key={id} value={id}>{name}</option>)}</select>
      <p role="status">{advice && advice!==offline?"Bedrock draft · Verify figures. ":""}{advice || "Comparing routes…"}</p>
      {advice===offline && <button className="action" disabled={busy} onClick={()=>void ask()}>Retry AI</button>}
      <form onSubmit={e=>{e.preventDefault();command(query);}}>
        <label>Command center<input value={query} maxLength={325} placeholder="Why priority?" onChange={e=>type(e.target.value)}/></label>
        <small>Try “pause”, “resume”, “select routine” or “jump to hour 12”. Other questions go to Bedrock.</small>
        <div className="sim-tools"><button className="action" disabled={busy||listening}>Run</button>
        {Speech && <button type="button" className="action" disabled={busy||listening} onClick={dictate}>{listening?"Listening…":"Voice command"}</button>}</div>
      </form>
      <p role="status">{busy && advice?"Checking…":reply}</p>
    </aside>
    <footer>
      <button className="action primary" disabled={!approved} onClick={()=>{if(hour===24)seek(0);play(!playing);}}>{playing?"Pause":hour===24?"Replay":"Play"}</button>
      <select className="action" aria-label="Playback speed" value={speed} onChange={e=>rate(+e.target.value)}>
        {[.5,1,2,4].map(n=><option key={n} value={n}>{n}×</option>)}</select>
      <div>Hour {hour.toFixed(1)} / 24 · {status}
        <input aria-label="Crisis hour" disabled={!approved} type="range" min={0} max={24} step={.05} value={hour} onChange={e=>{play(false);seek(+e.target.value);}}/></div>
      <strong>{now.stock} kits · {now.delivered} delivered</strong>
    </footer>
  </>;
}



