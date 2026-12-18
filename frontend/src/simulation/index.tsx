import Crisis from "./Crisis";
import { useEffect, useRef, useState } from "react";
import { Maximize, Pause, Play, RotateCcw } from "lucide-react";
import { Action } from "../components/ui";
import { sample } from "../useWorkspace";
import Globe from "./Globe";
import { forecast } from "./forecast";
import { Briefing, Weather } from "./Services";
import { roads, roadLabel, type Road } from "./roads";
import "./simulation.css";

const [destination, ...depots] = sample.inventory;

export default function Simulation() {
  const [crisis,setCrisis]=useState(false);
  const root = useRef<HTMLElement>(null);
  const [days, setDays] = useState(3);
  const [source,setSource]=useState(depots[0]);
  const [blocked,setBlocked]=useState("");
  const [snow,setSnow]=useState(false);
  const [forecastSnow,setForecastSnow]=useState(false);
  const [custom,setCustom]=useState<Road>();
  const depot=source.warehouse_id;
  const [usage, setUsage] = useState(10);
  const [capacity, setCapacity] = useState(45);
  const scenario={days,usage,capacity,depot};
  const [progress, setProgress] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [message, setMessage] = useState("");
  const [presetStatus,setPresetStatus]=useState("");
  function preset(save:boolean) {
    try {
      const key="defensight.exercise.v1";
      if(save){
        localStorage.setItem(key,JSON.stringify(scenario));
        setPresetStatus("Saved on this browser.");
        return;
      }
      const p=JSON.parse(localStorage.getItem(key) || "null");
      const match=depots.find(d=>d.warehouse_id===p?.depot);
      if(!match || ![p.days,p.capacity,p.usage].every(Number.isInteger) ||
         p.days<1 || p.days>10 || p.capacity<1 || p.capacity>150 || p.usage<0 || p.usage>30) {
        setPresetStatus("No valid preset on this browser."); return;
      }
      rewind();setBlocked("");setCustom(undefined);setSource(match);
      setDays(p.days);setCapacity(p.capacity);setUsage(p.usage);
      setPresetStatus("Loaded preset. Both depots are available.");
    } catch {setPresetStatus("Browser storage unavailable.");}
  }
  const plan = forecast(days, usage, capacity, destination, source);
  const ranked = depots.filter(d=>d.warehouse_id!==blocked).map(d=>({
    id:d.warehouse_id, gap:forecast(days,usage,capacity,destination,d).gap,
    duration:roads[d.warehouse_id].duration,
  })).sort((a,b)=>a.gap-b.gap || a.duration-b.duration);
  function rewind() { setPlaying(false); setProgress(0); }
  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => setProgress(p => Math.min(1, p + 1 / (days * 40))), 50);
    return () => window.clearInterval(timer);
  }, [playing, days]);
  useEffect(() => { if (progress === 1) setPlaying(false); }, [progress]);

  function slider(label:string, value:number, max:number, change:(next:number) => void, min=0) {
    return <label><span>{label}<b>{value}</b></span>
      <input type="range" min={min} max={max} value={value}
        onChange={e => {rewind(); change(e.target.valueAsNumber);}}/></label>;
  }
  const consumed = Math.floor(progress * days * usage + 1e-8);
  const balance = destination.quantity - consumed + (progress === 1 ? plan.load : 0);
  return <main ref={root} className="sim">
    {crisis ? <Crisis exit={()=>setCrisis(false)}/> : <>
    <header>
      <Action href="#dashboard">Dashboard</Action>
      <strong>Winter relief · Simulation</strong>
      {document.fullscreenEnabled && <button className="action" aria-label="Toggle fullscreen"
        onClick={() => (document.fullscreenElement ? document.exitFullscreen() : root.current!.requestFullscreen())
          .catch(() => setMessage("Fullscreen unavailable"))}><Maximize size={17}/></button>}
    </header>
    <section className="sim-stage">
      <Globe progress={progress} depot={depot} road={custom ?? roads[depot]} closure={blocked?roads[blocked]:undefined} snow={snow || forecastSnow}/>
      <div className="sim-credit">{custom?"Amazon Location":"OSRM snapshot"} · <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></div>
    </section>
    <aside>
      <button className="action primary crisis-launch" onClick={()=>{rewind();setCrisis(true);}}>Run Crisis Demo</button>
      <div className="caption cyan">Fictional route · Medical kits</div>
      <h1>North shelter</h1>
      <p>{destination.quantity} on hand · {destination.minimum_stock} in reserve required</p>
      <div className="sim-depots">{depots.map(d=>{
        const id=d.warehouse_id;
        const offer=forecast(days,usage,capacity,destination,d);
        return <button key={id} disabled={blocked===id} aria-pressed={id===depot}
          onClick={()=>{rewind();setSource(d);setCustom(undefined);}}>
          <b>{id} · {blocked===id?"Blocked":offer.load+" kits"}</b>
          <small>{roadLabel(roads[id])}</small></button>;
      })}</div>
      <small>Suggested {ranked[0].id} · smallest gap, then shortest snapshot drive</small>
      <button className="text-button" onClick={()=>{
        rewind();setCustom(undefined);
        if(blocked) setBlocked("");
        else {setBlocked(depot);setSource(depots.find(d=>d!==source)!);}
      }}>{blocked?"Reopen "+blocked:"Simulate "+depot+" closure"}</button>
      <small>{custom?"AWS road estimate · "+roadLabel(custom)+". ":""}Drive times exclude winter delays. Set total lead time below.</small>
      {slider("Delivery lead time (days)", days, 10, setDays, 1)}
      {slider("Daily use (kits)", usage, 30, setUsage)}
      {slider("Vehicle capacity", capacity, 150, setCapacity, 1)}
      <div className="sim-stats">
        <div>Needed<b>{plan.required}</b></div>
        <div>On board<b>{plan.load}</b></div>
        <div>Gap<b>{plan.gap}</b></div>
      </div>
      <p>{depot} retains {plan.remaining} kits · minimum {source.minimum_stock}</p>
      <div className="sim-alert" aria-live="polite">
        {plan.bridge > 0 ? <>Stock runs out after {(plan.coverage * 24).toFixed(1)} hours.
          Arrange {plan.bridge} kits early to cover use before arrival. </> : "Stock lasts until arrival. "}
        {plan.gap > plan.bridge ? <>After that, source {plan.gap - plan.bridge} more kits to restore the reserve.</> :
          plan.bridge > plan.gap ? <>Move {plan.bridge - plan.gap} kits from this load into the early delivery.</> :
          "The planned deliveries cover demand and reserve."}
      </div>
      <small>Fictional exercise · No inventory changes. {message}</small>
      <h2>Winter conditions</h2>
      <label><input type="checkbox" checked={snow} onChange={e=>setSnow(e.target.checked)}/> Simulate snowfall</label>
      <Weather onSnow={setForecastSnow}/>
      <Briefing key={JSON.stringify(scenario)} scenario={scenario} required={plan.required} load={plan.load}
        early={plan.bridge} onRoad={road=>{rewind();setCustom(road);}}/>
      <div className="sim-tools">
        <button className="action" onClick={()=>preset(true)}>Save locally</button>
        <button className="action" onClick={()=>preset(false)}>Load preset</button>
      </div>
      <small role="status">{presetStatus}</small>
    </aside>
    <footer>
      <button className="action primary" onClick={() => {
        if (progress === 1) setProgress(0);
        setPlaying(progress === 1 || !playing);
      }}>{playing ? <Pause size={16}/> : <Play size={16}/>}{playing ? "Pause" : progress === 1 ? "Replay" : "Play"}</button>
      <button className="action" aria-label="Restart timeline" onClick={rewind}><RotateCcw size={16}/></button>
      <div><span>Day {(progress * days).toFixed(1)} / {days} · {progress === 1 ? "Arrived" : progress ? "In transit" : "Ready"}</span>
        <input aria-label="Delivery timeline" type="range" min="0" max="1000" value={Math.round(progress * 1000)}
          onChange={e => {setPlaying(false); setProgress(e.target.valueAsNumber / 1000);}}/></div>
      <strong>{balance < 0 ? -balance + " unmet" : balance + " kits left"}</strong>
    </footer></>}
  </main>;
}
