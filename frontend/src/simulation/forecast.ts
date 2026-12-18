export function forecast(days: number, usage: number, capacity: number,
  destination: {quantity: number; minimum_stock: number},
  source: {quantity: number; minimum_stock: number}) {
  const demand = days * usage;
  const required = Math.max(0, destination.minimum_stock + demand - destination.quantity);
  const spare = Math.max(0, source.quantity - source.minimum_stock);
  const load = Math.min(required, capacity, spare);
  return {
    required, load, gap: required - load,
    bridge: Math.max(0, demand - destination.quantity),
    remaining: source.quantity - load,
    coverage: usage ? destination.quantity / usage : Infinity,
  };
}
