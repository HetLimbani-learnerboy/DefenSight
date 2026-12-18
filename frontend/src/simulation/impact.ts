export function impact(hour:number, arrival:number) {
  const baseline=20-hour*20/18;
  const delivered=hour>=arrival?60:0;
  return {delivered,stock:Math.floor(Math.max(0,baseline+delivered)),
    unmet:Math.ceil(Math.max(0,-baseline-delivered)),margin:18-arrival};
}
