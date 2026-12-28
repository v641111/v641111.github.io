/* City pages keep monthly series as a first month and a count; plot.js wants dates (month ends). Runs before it. */
Object.keys(D.ch).forEach(function(k){var c=D.ch[k];if(c.x0==null)return;c.x=[];for(var i=0;i<c.n;i++)c.x.push(new Date(Date.UTC(Math.floor((c.x0+i)/12),(c.x0+i)%12+1,0)).toISOString().slice(0,10))});
