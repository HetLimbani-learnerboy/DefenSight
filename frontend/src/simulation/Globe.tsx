import "cesium/Build/Cesium/Widgets/widgets.css";
import { BoundingSphere, Cartesian2, Cartesian3, Color, HeadingPitchRange, ImageryLayer,
  OpenStreetMapImageryProvider, PolylineGlowMaterialProperty, Viewer, ConstantPositionProperty,
  createGooglePhotorealistic3DTileset, CesiumTerrainProvider, IonResource, HeightReference, LabelStyle } from "cesium";
import { useEffect, useRef, useState } from "react";
import { Transforms, HeadingPitchRoll, ConstantProperty } from "cesium";
import type { Road } from "./roads";
import { IonImageryProvider, UrlTemplateImageryProvider, Credit } from "cesium";

const ion = import.meta.env.VITE_CESIUM_ION_TOKEN?.trim();
const google = import.meta.env.VITE_GOOGLE_MAPS_KEY?.trim();
const offset = (radius:number) => new HeadingPitchRange(0, -0.83, radius * 3.35);

export default function Globe({progress, road, depot, snow, closure, dispatched=true}: {
  progress:number; road:Road; depot:string; snow:boolean; closure?:Road; dispatched?:boolean;
}) {
  const host = useRef<HTMLDivElement>(null);
  const viewer = useRef<Viewer | null>(null);
  const [failed, setFailed] = useState(false);
  const [mode, setMode] = useState("satellite");
  const [imagery,setImagery] = useState("");
  const [notice,setNotice] = useState("");
  const [tour,setTour] = useState(false);
  const track = useRef<{bounds:BoundingSphere; at:(p:number)=>Cartesian3} | null>(null);
  useEffect(() => {
    if (!host.current || failed) return;
    let map: Viewer | undefined;
    let disposed = false;
    try {
      const satellite = mode === "satellite";
      const layer = new ImageryLayer(satellite ? new UrlTemplateImageryProvider({
        url:"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpg",
        maximumLevel:8, credit:new Credit("NASA Worldview / GIBS",true),
      }) : new OpenStreetMapImageryProvider({url:"https://tile.openstreetmap.org/"}));
      layer.brightness = satellite ? 1 : 0.52;
      layer.saturation = satellite ? 1 : 0.55;
      setImagery(satellite ? "NASA Blue Marble" : "");
      map = new Viewer(host.current, {
        baseLayer: mode === "google" ? false : layer, timeline:false, animation:false, geocoder:false, homeButton:false,
        fullscreenButton:false, navigationHelpButton:false, selectionIndicator:false,
        infoBox:false, baseLayerPicker:false, sceneModePicker:false, requestRenderMode:true,
        maximumRenderTimeChange:Infinity, scene3DOnly:true,
      });
      const v = map;
      viewer.current = v;
      v.scene.renderError.addEventListener(() => { if (!disposed) setFailed(true); });
      v.scene.globe.baseColor = Color.fromCssColorString("#20394b");
      layer.errorEvent.addEventListener(() => {if (!disposed) setNotice("Map tiles unavailable");});
      if (satellite && ion) {
        void IonImageryProvider.fromAssetId(3954,{accessToken:ion}).then(provider=>{
          if(disposed) return;
          const overlay=v.imageryLayers.addImageryProvider(provider);
          setImagery("Ion Sentinel-2");
          provider.errorEvent.addEventListener(()=>{
            if(!disposed && v.imageryLayers.contains(overlay)){
              v.imageryLayers.remove(overlay);
              setImagery("NASA Blue Marble");
              v.scene.requestRender();
            }
          });
          v.scene.requestRender();
        }).catch(()=>{if(!disposed) setImagery("NASA Blue Marble");});
      }
      async function load() {
        try {
          if (mode === "terrain" || (satellite && ion)) {
            const terrain = await CesiumTerrainProvider.fromUrl(await IonResource.fromAssetId(1,{accessToken:ion}));
            if (!disposed) v.terrainProvider = terrain;
          } else if (mode === "google") {
            const tiles = await createGooglePhotorealistic3DTileset({key:google,onlyUsingWithGoogleGeocoder:true});
            if (disposed) return tiles.destroy();
            v.scene.globe.show = false;
            v.scene.primitives.add(tiles);
          }
          if (!disposed) v.scene.requestRender();
        } catch {
          if (!disposed) {
            setNotice("3D layer unavailable");
            if(!satellite) setMode("map");
          }
        }
      }
      void load();
    } catch { setFailed(true); }
    return () => {
      disposed = true;
      viewer.current = null;
      if (map && !map.isDestroyed()) map.destroy();
    };
  }, [failed,mode]);

  useEffect(() => {
    const v = viewer.current;
    if (!v) return;
    v.camera.cancelFlight();
    v.entities.removeAll();
    const points = road.points.map(([x,y]) => Cartesian3.fromDegrees(x,y));
    const closed = closure?.points.map(([x,y]) => Cartesian3.fromDegrees(x,y)) ?? [];
    const bounds = BoundingSphere.fromPoints([...points,...closed]);
    if (closed.length) {
      v.entities.add({polyline:{positions:closed,clampToGround:true,width:7,material:Color.fromCssColorString("#ff384b")}});
      const storm = closed[Math.floor(closed.length/2)];
      v.entities.add({position:storm,
        ellipse:{semiMajorAxis:12500,semiMinorAxis:9000,material:Color.ALICEBLUE.withAlpha(.24)},
        label:{text:"WH-B | Snow closure",font:"bold 14px sans-serif",showBackground:true,
          backgroundColor:Color.DARKRED,disableDepthTestDistance:Infinity,pixelOffset:new Cartesian2(0,-22)}});
    }
    const distances = [0];
    for(let i=1;i<points.length;i++) distances.push(distances[i-1]+Cartesian3.distance(points[i-1],points[i]));
    function at(p:number) {
      const d = p*distances[distances.length-1];
      let i=1;
      while (i<points.length-1 && distances[i]<d) i++;
      return Cartesian3.lerp(points[i-1],points[i],(d-distances[i-1])/(distances[i]-distances[i-1] || 1),new Cartesian3());
    }
    track.current = {bounds,at};
    v.entities.add({polyline:{positions:points,clampToGround:true,width:9,
      material:new PolylineGlowMaterialProperty({glowPower:0.32,color:Color.CYAN})}});
    for (const i of [0,1]) {
      const color = Color.fromCssColorString(i ? "#ffca72" : "#5cdeee");
      v.entities.add({position:at(i),
        point:{pixelSize:22,color,outlineColor:Color.BLACK,outlineWidth:2,disableDepthTestDistance:Infinity},
        label:{text:i ? "North shelter" : depot+" depot",font:"bold 14px sans-serif",style:LabelStyle.FILL_AND_OUTLINE,
          fillColor:color,showBackground:true,pixelOffset:new Cartesian2(0,-29),disableDepthTestDistance:Infinity}});
    }
    for (let i=0;i<(closure?2:1);i++) {
      v.entities.add({id:"truck"+i,position:at(0),show:false,
        model:{uri:new URL("./truck.gltf",import.meta.url).href,minimumPixelSize:44,
          heightReference:HeightReference.CLAMP_TO_GROUND,runAnimations:false}});
    }
    v.camera.viewBoundingSphere(bounds,offset(bounds.radius));
    v.scene.requestRender();
  }, [road,depot,mode,closure]);
  useEffect(() => {
    const map = viewer.current;
    const path = track.current;
    if (!map || !path) return;
    for (let i=0;i<2;i++) {
      const truck=map.entities.getById("truck"+i);
      if (!truck) continue;
      // Exaggerated spacing at regional scale. Both trucks dock together.
      const p=Math.max(0,progress-i*Math.min(.14,(1-progress)*.7));
      truck.show=dispatched && (!i || (p>0 && p<1));
      const pos=path.at(p);
      const ahead=path.at(Math.min(1,p+.003));
      const behind=path.at(Math.max(0,p-.003));
      const delta=Cartesian3.subtract(ahead,behind,new Cartesian3());
      const up=Cartesian3.normalize(pos,new Cartesian3());
      const east=Cartesian3.normalize(Cartesian3.cross(Cartesian3.UNIT_Z,up,new Cartesian3()),new Cartesian3());
      const north=Cartesian3.cross(up,east,new Cartesian3());
      const heading=Math.atan2(-Cartesian3.dot(delta,north),Cartesian3.dot(delta,east));
      truck.position=new ConstantPositionProperty(pos);
      truck.orientation=new ConstantProperty(Transforms.headingPitchRollQuaternion(pos,new HeadingPitchRoll(heading,0,0)));
    }
    map.scene.requestRender();
  }, [progress,road,mode,closure,dispatched,depot]);
  function camera(fly:boolean) {
    const v=viewer.current, box=track.current?.bounds;
    if (!v || !box) return;
    v.camera.cancelFlight();
    setTour(fly);
    if(fly) v.camera.setView({destination:Cartesian3.fromDegrees(78,30,9000000)});
    v.camera.flyToBoundingSphere(box,{duration:fly?5:1,offset:offset(box.radius),
      complete:()=>setTour(false),cancel:()=>setTour(false)});
  }
  if (failed) return <div className="sim-route">
    <p>3D unavailable · Route preview</p>
    <progress aria-label="Shipment progress" value={progress} max={1}/>
    <div>{depot} depot → WH-A shelter</div>
  </div>;
  return <>
    <div ref={host} className="sim-map" aria-label="Interactive 3D relief route"/>
    {snow && <div className="sim-snow" aria-hidden/>}
    <div className="sim-home">
      <button className="action" onClick={()=>camera(false)}>Recenter</button>
      <button className="action" onClick={()=>camera(!tour)}>{tour?"Stop flight":"Fly in"}</button>
      <select className="action" aria-label="Map layer" value={mode}
        onChange={e=>{setNotice("");setMode(e.target.value);}}>
        <option value="satellite">Satellite</option>
        <option value="map">Street map</option>
        {ion && <option value="terrain">Ion terrain</option>}
        {google && <option value="google">Google 3D</option>}
      </select>
      {imagery && <small>{imagery}</small>}
      {notice && <small>{notice}</small>}
    </div>
  </>;
}
