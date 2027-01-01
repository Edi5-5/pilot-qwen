/* Pilot Qwen | Nimmt Ton auf und gibt ihn als 16-Bit-Zahlen weiter. Läuft im Ton-Faden des Browsers. */
class Mikro extends AudioWorkletProcessor{constructor(){super();this.b=new Int16Array(1600);this.n=0}
 process(e){const k=e[0][0];if(k)for(const x of k){this.b[this.n++]=Math.max(-1,Math.min(1,x))*32767;if(this.n===1600){this.port.postMessage(this.b);this.b=new Int16Array(1600);this.n=0}}return true}}
registerProcessor('mikro',Mikro)
