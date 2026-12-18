import {useEffect, useRef, useState} from "react";
import {roadLabel, type Road} from "./roads";

export function Weather({onSnow}:{onSnow:(value:boolean)=>void}) {
  const [status,setStatus]=useState("Check conditions at North shelter.");
  const [busy,setBusy]=useState(false);
  const [expires,setExpires]=useState(0);
  async function refresh(){
    if (Date.now()<expires) return;
    setBusy(true);
    try {
      const url="https://api.open-meteo.com/v1/forecast?latitude=30.32&longitude=78.03&current=temperature_2m,wind_speed_10m,snowfall,visibility&hourly=snowfall,visibility&forecast_hours=24&timezone=Asia%2FKolkata";
      const response=await fetch(url,{signal:AbortSignal.timeout(10000)});
      if(!response.ok) throw Error();
      const {current:c,hourly:h}=await response.json();
      if (!c.time || h.snowfall.length!==24 || h.visibility.length!==24 ||
          ![c.temperature_2m,c.wind_speed_10m,c.visibility,c.snowfall,...h.snowfall,...h.visibility].every(Number.isFinite)) throw Error();
      const snow=h.snowfall.reduce((sum:number,x:number)=>sum+x,0);
      const visibility=Math.min(...h.visibility);
      setStatus(c.time.replace("T"," ")+" IST · "+c.temperature_2m+" °C · wind "+c.wind_speed_10m+
        " km/h · visibility "+(c.visibility/1000).toFixed(1)+" km. Next 24 h · "+snow.toFixed(1)+
        " cm snow · lowest visibility "+(visibility/1000).toFixed(1)+" km."+
        (snow>0 || visibility<1000?" Try a longer delay.":"")+" No road closures inferred.");
      onSnow(snow>0 || c.snowfall>0);
      setExpires(Date.now()+60000);
    } catch { setStatus("Weather unavailable. Use the manual scenario."); onSnow(false); }
    finally {setBusy(false);}
  }
  return <section><button className="action" disabled={busy} onClick={refresh}>{busy?"Checking…":"Check weather"}</button>
    <p role="status">{status} <a href="https://open-meteo.com/">Open-Meteo</a> · Cached for one minute.</p></section>;
}

type Scenario = {days:number;usage:number;capacity:number;depot:string};
type ResponseData = {models?:Record<string,string>;defaultModel?:string;text?:string;audio?:string;enabled?:string[];topic?:string;roads?:Road[];load?:number;required?:number;early?:number};
const buttons: Record<string,string> = {routes:"Amazon routes",brief:"Bedrock briefing",voice:"Polly voice",save:"Save preset to DynamoDB",alert:"Send SNS test"};
export function Briefing({scenario,required,load,early,onRoad}:{
  scenario:Scenario;required:number;load:number;early:number;onRoad:(r:Road)=>void;
}) {
  const local=["localhost","127.0.0.1"].includes(location.hostname) && location.port==="5173";
  const [result,setResult]=useState<ResponseData>({});
  const [options,setOptions]=useState<ResponseData>({});
  const [model,setModel]=useState<string>();
  const [busy,setBusy]=useState(false);
  const cancel=useRef(new AbortController());
  const audio=useRef<HTMLAudioElement|null>(null);
  const spoken=useRef(false);
  const text="North shelter needs "+required+" kits. "+scenario.depot+" can send "+load+
    ". Reserve gap "+(required-load)+". "+early+" of the total are needed before arrival.";
  useEffect(()=>{
    cancel.current=new AbortController();
    return ()=>{
      cancel.current.abort();
      audio.current?.pause();
      if(spoken.current) window.speechSynthesis?.cancel();
    };
  },[]);
  async function run(action:string){
    if(action==="alert" && !window.confirm("Send an actual exercise message to all subscribers of "+options.topic+"? "+options.text)) return;
    setBusy(true);
    const signal=cancel.current.signal;
    try{
      const response=await fetch("http://127.0.0.1:8011/scenario",{method:"POST",
        headers:{"Content-Type":"application/json"},signal:AbortSignal.any([signal,AbortSignal.timeout(24000)]),
        body:JSON.stringify({...scenario,action,model:action==="brief"?model:undefined,confirm:action==="alert"})});
      if(!response.ok) throw Error();
      const data:ResponseData=await response.json();
      if(signal.aborted) return;
      if(action==="check"){
        if(data.required!==required || data.load!==load || data.early!==early) throw Error();
        setOptions({...data});
        setModel(prev=>prev && data.models?.[prev] ? prev : data.defaultModel);
        data.text="SAM build verified locally. "+data.text;
      }
      if(action==="brief") data.text=(options.models?.[model ?? ""] ?? "Bedrock")+" draft · Verify against the figures. "+data.text;
      if(action==="routes" && !data.roads?.length) throw Error();
      setResult(data);
    } catch { if(!signal.aborted) setResult({text:action==="check"?"Local SAM helper unavailable. Browser simulation still works.":"AWS request not confirmed. Check the sandbox before retrying."}); }
    finally {if(!signal.aborted) setBusy(false);}
  }
  return <section>
    <h2>Exercise briefing</h2>
    <p>{text}</p>
    <div className="sim-tools">
      {"speechSynthesis" in window && <button className="action" onClick={()=>{
        window.speechSynthesis.cancel(); spoken.current=true;
        const speech=new SpeechSynthesisUtterance(text);
        speech.onerror=()=>setResult({text:"Browser voice unavailable."});
        window.speechSynthesis.speak(speech);
      }}>Read aloud</button>}
      {local && <button className="action" disabled={busy} onClick={()=>run("check")}>Check SAM build</button>}
    </div>
    {!!options.enabled?.length && <div className="sim-tools"><small>AWS sandbox · May incur charges</small>
      {options.models && <label style={{width:"100%"}}>Briefing model
        <select className="action" style={{width:"100%"}} disabled={busy} value={model}
          onChange={e=>{setModel(e.target.value);setResult({});}}>
          {Object.entries(options.models).map(([id,name])=><option key={id} value={id}>{name}</option>)}
        </select>
      </label>}
      {options.enabled.map(op=><button key={op} disabled={busy} className="action" onClick={()=>run(op)}>{buttons[op]}</button>)}
    </div>}
    <p role="status">{busy?"Working…":result.text}</p>
    {result.audio && <audio controls ref={audio} src={"data:audio/mpeg;base64,"+result.audio}/>}
    {result.roads?.map((road,i)=><button className="action" key={i} onClick={()=>onRoad(road)}>Use route {i+1} · {roadLabel(road)}</button>)}
  </section>;
}
