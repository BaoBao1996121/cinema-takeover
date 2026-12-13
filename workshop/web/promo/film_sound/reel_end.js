// The last source frame stays visible. Walk up from beneath the car to the roof
// with the actual free-camera controls; use the same rail during capture and play.
s=filmAt(28380);
section='tail';gate=1;
const [az,el,len,f,roll,z]=curve([
  [36,-26,23,46,590,-5,0],
  [36.62,-40,13,52,618,-3,-.6],
  [37.52,-64,-3,61,626,1,-1.2],
  [38.52,-98,-22,70,645,3,-2.6],
  [39.32,-122,-32,76,650,2,-3],
  [40,-133,-36,79,658,1,-3],
  [40.5,-140,-39,81,670,0,-3]
],t);
const head=markCam(0,az,el,len,f,zero);
cam=aim(head.e,[0,0,z],f,axisZ,roll);
