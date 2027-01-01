const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');

const html = fs.readFileSync(path.join(__dirname, 'HMI_Simulator.html'), 'utf8');
const fullScript = html.split('<script>')[1].split('</script>')[0];
const tmpFile = path.join(__dirname, '.tmp_full_script_check.js');
fs.writeFileSync(tmpFile, fullScript, 'utf8');
execFileSync(process.execPath, ['--check', tmpFile], { stdio: 'inherit' });
fs.unlinkSync(tmpFile);
console.log('[OK] Full inline JS syntax check passed (node --check).');

const core = fullScript.split('// SIM_CORE_START')[1].split('// SIM_CORE_END')[0];
const ctx = {};
vm.createContext(ctx);
vm.runInContext(core + '\nthis.__api = { createSim, simStep, simReadHolding, simWriteHolding, isProtectedVentActive };', ctx);
const { createSim, simStep, simReadHolding, simWriteHolding } = ctx.__api;

let pass = 0, fail = 0;
function assert(cond, msg) {
  if (cond) { pass++; console.log('  [OK]', msg); }
  else { fail++; console.log('  [ERR]', msg); }
}
function advanceSim(st, simMs) {
  const steps = Math.ceil(simMs / 100);
  for (let i = 0; i < steps; i++) simStep(st, 100 / st.simSpeed);
}

console.log('=== Test HMI Simulator Modbus & Safety Core ===');
// 1. Power-on 60s purge & fan interlock
let st = createSim();
assert(st.probes.filter(p => p.enabled).length === 6, 'Default 6 probes enabled');
advanceSim(st, 1000);
assert(simReadHolding(st, 0x0110, 1)[0] & 1, 'Power-on pre-vent commands fan 1 ON');
let rStop = simWriteHolding(st, 0x0200, 2);
assert(rStop.ok === false && rStop.ex === 4 && simReadHolding(st, 0x0107, 1)[0] === 2, 'Remote stop rejected during power-on safety vent (ex=4, 0x0107=2)');
advanceSim(st, 65000);
assert(st.sysState === 0 && (simReadHolding(st, 0x0110, 1)[0] & 1) === 0, 'After 60s purge with no person, fans stop and system normal');

// 2. Remote vent start/stop allowed when no safety vent
assert(simWriteHolding(st, 0x0200, 1).ok === true, 'Remote start fan allowed');
advanceSim(st, 200);
assert((simReadHolding(st, 0x0110, 1)[0] & 1) !== 0, 'Remote vent drives fan KA command');
assert(simWriteHolding(st, 0x0200, 2).ok === true, 'Remote stop fan allowed when only manual remote vent active');
advanceSim(st, 200);
assert((simReadHolding(st, 0x0110, 1)[0] & 1) === 0, 'Fans stop after remote stop cancels remote_vent_on');

// 3. Personnel entry pre-vent & count clear
st.personCount = 1;
advanceSim(st, 200);
assert(st.sysState === 1 && (simReadHolding(st, 0x0100, 1)[0] & 8) !== 0, 'Person entry enters SYS_PRE_VENT (state=1, bit3 set)');
assert(simWriteHolding(st, 0x0200, 4).ok && st.personCount === 0, 'Person clear command (cmd=4) resets person count');
advanceSim(st, 200);

// 4. Level 1 alarm, mute keeps lights, stop rejected
st.probes[0].ppm = 180; // between L1 150 and L2 300 so L1 is isolated first
advanceSim(st, 4000);
assert(st.sysState === 3, 'C4F7N 180ppm (between 150 and 300) triggers L1 alarm within slow channel delay');
assert(simWriteHolding(st, 0x0200, 2).ex === 4, 'Stop fan rejected during L1 gas alarm');
simWriteHolding(st, 0x0200, 3);
let sw = simReadHolding(st, 0x0100, 1)[0];
assert(st.voiceMuted === true && (sw & (1 << 13)) && (sw & 1), 'Mute sets ST_MUTED bit13 while L1 alarm bit0 and red strobe remain active');
simWriteHolding(st, 0x0200, 5);
sw = simReadHolding(st, 0x0100, 1)[0];
assert(st.voiceMuted === false && !(sw & (1 << 13)), 'Cancel mute clears ST_MUTED');

// 5. O2 L2 escalation
st.probes[1].o2 = 17.5;
advanceSim(st, 2000);
assert(st.sysState === 4 && (simReadHolding(st, 0x0100, 1)[0] & 2) !== 0, 'O2 17.5% escalates to SYS_ALARM_L2 (state=4)');

// 6. Recovery -> 10min blowdown -> normal
st.probes[0].ppm = 5; st.probes[1].o2 = 20.9; st.probes[1].ppm = 5;
advanceSim(st, 63000);
assert(st.sysState === 2, 'After 60s below recovery threshold enters BLOWDOWN');
assert((simReadHolding(st, 0x0100, 1)[0] & (1 | 2)) === 0 && (simReadHolding(st, 0x0110, 1)[0] & 1), 'Blowdown clears gas alarm bits but keeps fan command ON');
advanceSim(st, 610000);
assert(st.sysState === 0 && (simReadHolding(st, 0x0110, 1)[0] & 1) === 0, 'Blowdown finishes -> fans stop (assuming person cleared or pre-vent timer handled)');
// Note personCount may still be 0 here (cleared earlier)

// 7. Staged parameter write & commit magic & hysteresis validation
assert(simWriteHolding(st, 0x0300, 155).ok, 'Stage write to 0x0300 accepted');
assert(simReadHolding(st, 0x0300, 1)[0] === 155 && st.params[0] === 150, 'Staged value readable at 0x0300 while live param stays 150 before commit');
let badMagic = simWriteHolding(st, 0x031F, 0x1111);
assert(!badMagic.ok && badMagic.ex === 3 && st.params[0] === 150, 'Wrong commit magic returns ex=3 and does not apply staged params');
simWriteHolding(st, 0x0302, 200); // rec > th1
let badRel = simWriteHolding(st, 0x031F, 0x5A5A);
assert(!badRel.ok && badRel.ex === 3 && st.params[0] === 150, 'Cross-field violation (rec>=th1) returns ex=3 and keeps old params');
simWriteHolding(st, 0x0302, 120);
let good = simWriteHolding(st, 0x031F, 0x5A5A);
assert(good.ok && st.params[0] === 155 && st.pendingDirty === false, 'Valid params commit with magic 0x5A5A applies and clears dirty flag');

// 8. Probe offline triggers fault-vent & blocks remote stop
st.probes[0].offline = true;
advanceSim(st, 200);
sw = simReadHolding(st, 0x0100, 1)[0];
assert((sw & (1 << 10)) && (sw & (1 << 2)), 'Probe offline sets fault bit2 and probe-offline bit10');
assert(simWriteHolding(st, 0x0200, 2).ex === 4, 'Remote stop blocked during probe-fault safety ventilation');

console.log(`\nSummary: ${pass} assertions passed, ${fail} failed.`);
process.exit(fail > 0 ? 1 : 0);
