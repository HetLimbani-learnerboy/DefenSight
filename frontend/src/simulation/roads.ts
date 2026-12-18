import b from "./B.json";
import c from "./C.json";

export type Road = {distance:number; duration:number; points:number[][]};
export const roads: Record<string,Road> = {"WH-B": b[0], "WH-C": c[0]};
export const roadLabel = (r:Road) => Math.round(r.distance/1000)+" km · "+Math.round(r.duration/60)+" min";
