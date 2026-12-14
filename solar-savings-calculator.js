/* Transparent representative-day solar/battery savings model. No network or personal data. */
(function () {
  "use strict";
  function calculateSavings(i) {
    const fields = ["size", "yield", "use", "day", "rate", "feed", "battery", "eff"];
    if (fields.some(k => typeof i[k] !== "number" || !Number.isFinite(i[k]))) throw new Error("Enter a valid value for every required field.");
    if (i.size < 0 || i.size > 100 || i.yield < 0 || i.yield > 8 || i.use < 0 || i.use > 1000 ||
      i.day < 0 || i.day > 100 || i.rate < 0 || i.rate > 300 || i.feed < -100 || i.feed > 300 ||
      i.battery < 0 || i.battery > 100 || i.eff < 1 || i.eff > 100) throw new Error("Check the values against the ranges shown in the form.");
    for (const c of ["solarCost","batteryCost"]) if (i[c] !== null && (!Number.isFinite(i[c]) || i[c] < 0 || i[c] > 1000000)) throw new Error("Enter valid installed costs, or leave them blank.");
    const production = i.size * i.yield;
    const dayUse = i.use * i.day / 100;
    const direct = Math.min(production,dayUse);
    const surplus = Math.max(0,production-direct);
    const efficiency = i.eff/100;
    const remainingEveningUse = Math.max(0,i.use-dayUse);
    const charged = Math.min(surplus,i.battery/efficiency,remainingEveningUse/efficiency);
    const delivered = charged*efficiency;
    const importedSolar = Math.max(0,i.use-direct);
    const importedBoth = Math.max(0,i.use-direct-delivered);
    const exportedBoth = Math.max(0,surplus-charged);
    const days=365, price=i.rate/100, feed=i.feed/100;
    const baseline = i.use*price*days;
    const solarSavings = baseline - (importedSolar*price-surplus*feed)*days;
    const bothSavings = baseline - (importedBoth*price-exportedBoth*feed)*days;
    const extraSavings = bothSavings-solarSavings;
    const payback = (cost,savings) => cost===null || savings<=0 ? null : cost/savings;
    return {production:production*days,importedSolar:importedSolar*days,importedBoth:importedBoth*days,exportedBoth:exportedBoth*days,
      solarSavings,bothSavings,extraSavings,direct,charged,delivered,
      solarPayback:payback(i.solarCost,solarSavings),
      bothPayback:payback(i.solarCost===null||(i.battery>0&&i.batteryCost===null)?null:i.solarCost+(i.battery>0?i.batteryCost:0),bothSavings),
      batteryPayback:payback(i.battery>0?i.batteryCost:null,extraSavings)};
  }
  if (typeof module !== "undefined" && module.exports) module.exports={calculateSavings};
  if (typeof document === "undefined") return;
  const form=document.getElementById("savings-form"); if(!form)return;
  const el=id=>document.getElementById("sv-"+id);
  const n=id=>el(id).valueAsNumber;
  const opt=id=>el(id).value.trim()===""?null:n(id);
  const costFmt=new Intl.NumberFormat("en-AU",{style:"currency",currency:"AUD",maximumFractionDigits:0});
  const energyFmt=new Intl.NumberFormat("en-AU",{maximumFractionDigits:0});
  const money=value=>costFmt.format(Math.abs(value)<0.005?0:value);
  const energy=value=>energyFmt.format(value)+" kWh";
  const period=(value,cost,savings)=>cost===null?"Enter quote":savings<=0?"No positive savings":value===null?"Not applicable":value.toFixed(1)+" years";
  function render(){
    el("output").hidden=true;
    try {
      const i={size:n("size"),yield:n("yield"),use:n("use"),day:n("day"),rate:n("rate"),feed:n("feed"),battery:n("battery"),eff:n("eff"),solarCost:opt("solarcost"),batteryCost:opt("batcost")};
      const r=calculateSavings(i);
      el("solar-total").textContent=money(r.solarSavings);
      el("both-total").textContent=money(r.bothSavings);
      el("extra").textContent=money(r.extraSavings);
      el("generation").textContent=energy(r.production);
      el("import-solar").textContent=energy(r.importedSolar);
      el("import-both").textContent=energy(r.importedBoth);
      el("export-both").textContent=energy(r.exportedBoth);
      const combinedCost=i.solarCost===null||(i.battery>0&&i.batteryCost===null)?null:i.solarCost+(i.battery>0?i.batteryCost:0);
      el("payback-solar").textContent=period(r.solarPayback,i.solarCost,r.solarSavings);
      el("payback-both").textContent=period(r.bothPayback,combinedCost,r.bothSavings);
      el("payback-battery").textContent=i.battery===0?"No battery entered":period(r.batteryPayback,i.batteryCost,r.extraSavings);
      el("message").textContent="Illustrative annual comparison using your entered assumptions.";
      el("warning").textContent=r.extraSavings<0?"Under the entered rates and assumptions, adding a battery reduces the estimated savings. Actual operating strategy and time-of-use tariffs may change the result.":"Indicative comparison, not a guaranteed return. Results vary with weather, usage, tariffs and system performance.";
      el("output").hidden=false;
    }catch(error){el("message").textContent=error.message;}
  }
  form.addEventListener("submit",event=>{event.preventDefault();render();});
  render();
})();
