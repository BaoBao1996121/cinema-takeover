// Lighting deltas use the 3D bind pose. One low-resolution atlas per
// key contains several independent surface charts. Nothing is looked up
// at the user's pixel or via a film-camera transform.
uniform sampler2D lightingBook;
uniform vec4 lightingRect;
uniform vec3 lightLink;
uniform float lightingPhase,lightingStrength;
vec3 lampChart(){
    vec3 p=local;
    vec3 d=p-vec3(.0,4.442,-5.19);
    vec2 coord=vec2(.5);float zone=.0;
    if(role==23 || role==24){
        zone=1.;
        d=normalize(d/vec3(9.167,11.582,11.743));
        coord=vec2(atan(d.x,d.z)/6.2831853+.5,asin(clamp(d.y,-.9999999,.9999999))/2.821+.38);
    }else if(role==20||role==25||role==21||role==26||role==27){
        // The fitted face and the skull share the same continuous chart.
        // A mesh-specific UV address leaves a false line at their join.
        zone=2.;
        coord=vec2(atan(d.x,d.z)/5.914+.5,p.y/24.+.489);
    }else if(role==22){
        zone=3.;
        coord=vec2(atan(d.x,d.z)/6.2831853+.5,p.y/28.+.526);
    }else if(role>=30 && role<=41){
        if(bodyPart==.0){
            zone=4.;
            coord=vec2(p.x/84.+.5,p.y/102.+.775);
            if(p.z> -6.67)zone=5.;
        }else if(bodyPart==1.){
            zone=6.;
            coord=vec2(atan(p.x,p.z+3.)/6.2831853+.5,p.y/63.+1.027);
            if(role==32 || role==37 || role==40)zone=7.;
        }else if(bodyPart==2.){
            zone=8.;
            coord=vec2(p.x/64.+.5,(p.z-p.y-57.)/84.);
        }else if(bodyPart==3.){
            p=bindPoint;
            zone=p.x<.0?9.:10.;
            coord=vec2(.5+p.x/39.-sign(p.x)*.465,(p.y-p.z*.879)/92.+1.);
        }else if(bodyPart==4.){
            zone=11.;
            coord=vec2(p.x/87.+.5,(p.y-p.z*.378)/76.+.961);
        }else if(bodyPart==5.){
            zone=role==39?12.:13.;
            coord=vec2(p.x/55.+.5,(p.y+.25*p.z)/65.+.84);
        }
    }
    coord=clamp(coord,.0,1.);
    vec2 samplePos=zone==1.?vec2(1.5)+coord*vec2(237.,117.):
                   zone==2.?vec2(241.5,1.5)+coord*vec2(141.,117.):
                   vec2(1.5,121.5)+coord*vec2(61.,41.)+vec2(mod(zone-3.,6.)*64.,floor((zone-3.)/6.)*44.);
    return vec3(samplePos,zone);
}
vec3 corrected(vec3 c){
    if(lightingStrength<.0001 || diagnostic>.5)return c;
    vec3 v=lampChart();
    if(v.z<.5)return c;
    vec2 pixelSize=1./vec2(textureSize(lightingBook,0));
    vec3 a=textureLod(lightingBook,(v.xy+lightingRect.xy)*pixelSize,.0).rgb;
    vec3 b=textureLod(lightingBook,(v.xy+lightingRect.zw)*pixelSize,.0).rgb;
    // Per-channel, premultiplied, signed corrections in 1/510 units.
    vec3 current=mix(a,b,lightingPhase);
    if(lightLink.z>.0001){
        vec3 neighbour=textureLod(lightingBook,(v.xy+lightLink.xy)*pixelSize,.0).rgb;
        current=mix(current,neighbour,lightLink.z);
    }
    vec3 delta=(current-128./255.)*.5;
    float matte=lightingStrength;
    if(v.z==2.){
        // A small registration error at a collar, a lip or a rose can
        // leave a saturated stripe in the cheek illumination. Retain the
        // measured luminance and temper only chroma without desaturating
        // the underlying skin. Use the same control in reverse views.
        float luminance=dot(delta,vec3(.295,.589,.116));
        vec3 hue=delta-luminance;
        float strength=max(max(abs(hue.r),abs(hue.g)),abs(hue.b));
        float soft=1.-smoothstep(-5.1,-.52,local.y);
        float lim=mix(.018,.010,soft);
        delta=vec3(luminance)+hue*(.712-.176*soft)*min(1.,lim/max(strength,.0001));
        matte*=(1.-.321*offAxis)*smoothstep(-11.9,-8.76,local.y);
        float brow=smoothstep(3.14,4.11,local.y)*(1.-smoothstep(5.11,6.53,local.y));
        matte*=1.-brow*.433*smoothstep(.61,2.6,local.z);
    }
    if(v.z==4.||v.z==5.)matte*=.71;
    // A mismatched petal in a side observation cannot punch a dark
    // spot through a continuous sheet of wrapping tissue.
    if(v.z==13.)matte*=.47;
    if(v.z==6. && seatNo==1. && uv.x>2.5)matte*=.64;
    if(v.z==1. && seatNo==1.){
        float hairline=smoothstep(-3.91,1.39,local.z)*(1.-smoothstep(7.11,13.53,local.y));
        delta-=hairline*.919*max(vec3(.0),delta);
    }
    if(v.z==1. && seatNo==2.)matte*=.685;
    if(v.z==1. && seatNo==3.){
        // A saturated instrument behind fine ringlets should never
        // produce a blue spot when the camera comes around the forehead.
        float glow=smoothstep(-1.37,2.861,local.z)*(1.-smoothstep(9.,14.637,local.y));
        float blue=smoothstep(.003,.052,delta.b-delta.r);
        float y=dot(delta,vec3(.266,.627,.107));
        delta=mix(delta,vec3(y)*vec3(1.055,.995,.963),.87*glow*blue);
        matte*=1.-.77*glow;
    }
    return max(.009*min(c,vec3(1.)),c+matte*delta);
}
