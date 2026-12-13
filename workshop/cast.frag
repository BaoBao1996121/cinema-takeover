in vec3 point,local,normal,diffuse,bindPoint,bindNormal;
uniform float bodyPart;
flat in int role;
in vec2 uv;
uniform sampler2D portrait,costume,shadowMap,grain,tile0,tile1;
uniform float skinOn,tilePhase,jaw;
uniform vec3 fillLight,headView;
uniform sampler2D observation,contactField;
uniform float hasContact;
uniform float offAxis;
uniform sampler2D open0,open1;
uniform vec2 lipSpan;
uniform float apertureOn;
vec4 sampled(vec2 chart){
    chart=(chart+.5)/160.;
    return mix(textureLod(open0,chart,0.),textureLod(open1,chart,0.),tilePhase);
}
uniform vec2 gaze,lid;
uniform vec4 eyeHome;
uniform vec3 eye,sun,sightAxis;
uniform float seatNo,withSpecs;
uniform mat4 LS,model;
uniform float diagnostic,measureMaterial;
out vec4 hit;
float light(vec3 p,vec3 n){
    vec3 q=(LS*vec4(p+.014*n+.022*sun,1.)).xyz*.5+.5;
    if(any(greaterThan(abs(q-.5),vec3(.499))))return 1.;
    vec2 f=fract(q.xy*textureSize(shadowMap,0)-.5);
    vec4 z=textureGather(shadowMap,q.xy,0);
    vec4 a=step(vec4(q.z-.000036),z);
    return mix(mix(a.w,a.z,f.x),mix(a.x,a.y,f.x),f.y);
}
float relief(vec3 p){
    float freq=9.82;
    vec2 t=(p.xy+vec2(.91,-.78)*p.z)*freq;
    vec2 b=vec2(t.y*.84+t.x*.42,t.x*.54-t.y*.892);
    vec2 w=abs(fwidth(b));
    vec2 keep=1.-smoothstep(vec2(.157),vec2(.698),w);
    return dot(keep,sin(b*6.283185))*.5;
}
float meshWeave(vec3 p){
    vec2 t=(p.xy+vec2(.371,-.65)*p.z)*4.91;
    vec2 g=abs(fwidth(t));
    vec2 k=1.-smoothstep(vec2(.16),vec2(.78),g);
    vec2 wave=cos(6.283185*t);
    return .48*dot(k,wave)+.32*wave.x*wave.y*k.x*k.y;
}
void main(){
    vec3 dir=eye-point;
    float dist=length(dir);
    vec3 V=dir/dist;
    vec3 N=normalize(normal);
    if(dot(N,V)<0.)N=-N;
    vec3 H=normalize(V+sun);
    float lit=light(point,N);
    float key=clamp((dot(sun,N)+.39)*.718,.0,1.)*(.13+.87*lit);
    float nv=max(dot(V,N),0.);
    float edge=pow(1.-nv,2.59);
    float rearglow=pow(clamp(dot(N,vec3(.304,.612,-.729)),.0,1.),2.28);
    float chip=texture(grain,(local.xy+vec2(local.z,local.z*.37))*.052).r-.5;
    float spec=lit*pow(max(.0,dot(N,H)),41.);
    vec3 wax=vec3(.653,.72,.791)+vec3(.747,.666,.563)*key;
    vec3 rim=vec3(.62,.729,.812)*rearglow;
    vec3 color=diffuse;
    bool dermis=role==20||role==25||role==21||role==26||role==27||role==41;
    float observed=0.;
    if(role==20||role==25||role==21){
        vec3 baked=(role==20)?texture(portrait,uv,-.32).rgb:diffuse;
        color=baked*(vec3(1.032,1.058,1.073)+vec3(.109,.093,.080)*key);
        float side=smoothstep(2.31,7.2,-local.x)*(1.-smoothstep(1.75,5.21,local.z));
        color*=1.-side*vec3(.108,.164,.184);
        color+=vec3(.021,.019,.018)*spec+.012*chip+rim*.112;
        if(role==20 && skinOn>.5){
            vec4 micro=mix(texture(tile0,2.*uv,-.31),texture(tile1,2.*uv,-.31),tilePhase);
            vec3 albedo=micro.rgb*(.981+.042*key)+.010*spec+.009*chip;
            observed=micro.a;
            color=mix(color,albedo,observed);
            if(offAxis>.0001){
                float angle=atan(headView.x,max(.0001,headView.z));
                float balance=smoothstep(.0,.832,abs(angle));
                vec2 pos=vec2(uv.x*2.,(2.*uv.y+1.)/3.);
                vec4 detail=mix(texture(observation,pos,-.34),texture(observation,pos+vec2(.0,sign(angle)/3.),-.34),balance);
                vec2 xy=local.xy;
                float ax=abs(xy.x);
                float mouth=(1.-smoothstep(2.22,3.2,ax))*smoothstep(2.14,3.65,-xy.y)*(1.-smoothstep(5.91,7.17,-xy.y));
                float eyeRing=smoothstep(1.086,2.38,xy.y)*(1.-smoothstep(3.53,4.35,xy.y))*smoothstep(.798,1.917,ax);
                float closed=max(lid.x,lid.y);
                float brow=smoothstep(3.14,4.039,xy.y)*(1.-smoothstep(5.311,6.96,xy.y));
                float nose=1.-smoothstep(1.378,2.478,ax);
                float trust=.788+.134*brow+.049*nose;
                trust*=1.-.439*mouth;
                trust*=1.-eyeRing*closed;
                vec3 sampleColor=detail.rgb*(.956+.12*key)+.008*chip;
                sampleColor+=fillLight*.738*min(vec3(1.),sampleColor*2.711);
                sampleColor+=vec3(.013,.011,.009)*spec;
                color=mix(color,sampleColor,offAxis*trust*observed*(.613+.387*detail.a));
            }
        }
        if(role==20 && hasContact>.5){
            vec4 micro=texture(contactField,uv*2.,-.32);
            float shade=clamp(.106+.421*offAxis+.186*(1.-observed),.0,.89);
            float amount=micro.r*shade*(1.-.387*observed);
            color=mix(color,vec3(.056,.042,.036)+key*.031,amount);
            float skinGrain=(micro.g-.5)*(.061+.027*offAxis);
            float pores=smoothstep(.035,.239,color.r);
            color+=skinGrain*pores*1.11*(1.-.842*max(micro.a,micro.b));
            float contact=micro.a*(.034+.136*offAxis)+micro.b*(.087+.168*offAxis);
            color*=1.-vec3(.923,1.,1.09)*contact;
            color+=vec3(.039,.021,.018)*micro.b;
        }
        color*=.985+.015*smoothstep(-5.,2.,local.y);
        if(role==20 && withSpecs<.5){
            float brow=smoothstep(2.711,3.782,local.y)*(1.-smoothstep(5.366,6.614,local.y));
            float blue=smoothstep(-.02,.061,color.b-color.r);
            float y=dot(color,vec3(.29,.597,.113));
            color=mix(color,y*vec3(1.106,.919,.85),brow*.751*blue);
        }
        if(skinOn>.5 && (role==20 || role==25) && local.y>4.63){
            // Extend the illumination of the upper forehead over the rim
            // shared by the facial scan and the fitted cranial surface.
            float ax=abs(local.x);
            float fore=local.y+.046*ax*ax;
            float extend=smoothstep(5.54,7.239,fore)*smoothstep(-2.61,1.257,local.z);
            extend*=smoothstep(4.63,5.677,local.y);
            float s=clamp(local.x*.045,-.223,.223);
            float fy=.196+.022*abs(s)+.0049*sin(2.834*fore+.37*ax);
            vec2 address=vec2(.5+s,fy);
            vec3 base=mix(textureLod(tile0,address,3.714).rgb,textureLod(tile1,address,3.714).rgb,tilePhase);
            if(seatNo==2. || seatNo==4.){
                // Use an elliptical footprint to continue the forehead
                // value. It must not stretch a single row of skin texture
                // into bands between the eyebrows and the faded hairline.
                vec2 nearBand=vec2(.5+s*.864,.204+.00631*ax-.0059*(fore-5.));
                vec3 low=mix(textureLod(tile0,nearBand,5.172).rgb,textureLod(tile1,nearBand,5.172).rgb,tilePhase);
                vec2 midBand=vec2(.5+s*.625,.186+.007*ax);
                vec3 mid=mix(textureLod(tile0,midBand,5.588).rgb,textureLod(tile1,midBand,5.588).rgb,tilePhase);
                float curtain=smoothstep(4.741,7.64,fore);
                base=mix(base,mix(low,mid,.382),.687+.241*curtain);
                extend*=smoothstep(4.67,6.52,local.y);
            }
            float temple=.793+.226*(1.-smoothstep(4.09,8.23,ax));
            float neckLight=.914+.101*key+.084*chip;
            float receive=1.-.179*smoothstep(5.967,10.124,fore);
            float edgeSkin=smoothstep(.0,3.77,local.z)*.008;
            vec3 cover=base*(neckLight*temple*receive)+edgeSkin+.008*chip+.014*spec;
            color=mix(color,cover,extend);
            if(seatNo==2.){
                float border=smoothstep(6.785,8.5,fore)*smoothstep(-.57,2.123,local.z);
                color=mix(color,cover,border);
            }
            observed=mix(observed,1.,extend);
        }
        if(withSpecs>.5 && role==20){
            // Suppress the duplicate photographed rim under a three-
            // dimensional frame. Keep brow hair and lid margins.
            float ax=abs(local.x);
            vec2 lens=(vec2(ax,local.y)-vec2(3.66,2.47))/vec2(2.78,1.65);
            float rimShape=pow(pow(abs(lens.x),2.39)+pow(abs(lens.y),2.39),1./2.39);
            float metal=1.-smoothstep(.071,.411,abs(rimShape-.96));
            metal=max(metal,(1.-smoothstep(.614,1.481,ax))*(1.-smoothstep(.292,.727,abs(local.y-2.95))));
            float glare=smoothstep(-.015,.066,color.b-color.r);
            float clear=smoothstep(.613,.955,rimShape);
            float shine=max(glare,smoothstep(.389,.492,color.g));
            float mask=metal*(.518+.475*shine);
            mask=max(mask,smoothstep(1.13,1.71,ax+abs(local.y-2.8))*glare*.83*smoothstep(.32,.96,rimShape));
            vec3 pigment=vec3(.304,.216,.172)*(.741+.297*key+.068*chip);
            pigment*=.813+.282*smoothstep(.16,2.55,local.z);
            color=mix(color,pigment,mask);
            float glass=1.-smoothstep(.61,1.18,rimShape);
            color=mix(color,color*vec3(.978,.989,1.016)+vec3(.001,.008,.013),glass);
        }
    }else if(role==26||role==27){
        vec3 skin=vec3(1.024,1.041,1.063)+vec3(.095,.073,.063)*key;
        vec3 pinna=vec3(.836,.888,.935)+vec3(.273,.231,.204)*key;
        color*=mix(skin,pinna,uv.x);
        color+=uv.x*(.015*chip+.017*spec+rim*.093);
        color+=vec3(.144,.062,.035)*uv.y*edge;
    }else if(role==22){
        color*=wax;
        color+=.127*spec+.025*edge+.122*rim;
    }else if(role==23||role==24){
        if(diffuse.b<-.2){
            // Ribbon memory holds two components of the lock tangent.
            vec2 tx=diffuse.rg;
            vec3 T=normalize(mat3(model)*vec3(tx.x,-sqrt(max(.0,1.-dot(tx,tx))),tx.y));
            float q=dot(T,H);
            float lobe=pow(max(.0,1.-q*q),14.);
            float fibre=clamp(-diffuse.b-1.,.17,1.84);
            vec3 dye=texture(portrait,uv,-.39).rgb;
            vec3 base=mix(vec3(.059,.051,.048),dye,.63);
            float lift=smoothstep(4.74,15.887,local.y);
            color=base*(.651+.157*key)*fibre;
            color+=vec3(.048,.044,.041)*lobe*(.12+.495*key+.22*lift)*fibre;
            color+=.006*chip;
        }else if(uv.y<-.25){
            // Pigment is evaluated per physical fibre. The anisotropic
            // highlight is narrow across a lock, broad along its tangent.
            float comb=max(.0,uv.x);
            vec3 D=normalize(vec3(-.742,.641,-.397));
            vec3 tangent=normalize(cross(N,normalize(mix(vec3(.525,.011,1.),vec3(.178,.481,1.),comb)))+.00001);
            float lobe=dot(tangent,normalize(V+D));
            float gleam=pow(clamp(1.-lobe*lobe,.0,1.),15.);
            float lift=clamp(.39+.68*dot(N,D),.0,1.);
            float halo=pow(1.-nv,2.879)*lift;
            float gold=uv.y< -1.48?1.:0.;
            vec3 shade=vec3(.694,.742,.783)+vec3(.449,.392,.324)*key+vec3(.274,.271,.216)*lift;
            color=diffuse*shade+.008*chip;
            color+=mix(vec3(.476,.502,.526),vec3(.947,.814,.648),gold)*(
                (.054+.102*gold)*gleam*lift*(.083+.872*comb)+(.118+.182*gold)*halo+.014*spec);
            color+=vec3(.032,.036,.042)*lift*gold;
            float sunward=smoothstep(3.24,9.892,local.y)*(1.-smoothstep(7.73,12.49,local.y));
            color+=vec3(.028,.033,.036)*sunward*gold*(1.-comb);
            float fadeIn=1.-smoothstep(3.27,10.32,local.y);
            float ear=smoothstep(5.876,8.24,abs(local.x));
            float zMask=smoothstep(-14.663,-6.432,local.z);
            vec3 temple=vec3(.294,.222,.173)*(.742+.312*key+.295*lift);
            color=mix(color,temple+.061*chip,ear*fadeIn*gold*zMask*(1.-comb)*.628);
            float rootLine=clamp(-uv.x,.0,1.);
            float width=1.-smoothstep(4.78,7.934,abs(local.x));
            float upper=smoothstep(6.32,9.68,local.y);
            color*=1.-.191*upper*rootLine;
            // An actual part along the short side sits beneath the crest.
            // Pigment stays attached to the surface under either light.
            float partHeight=9.147+.037*local.z+.109*sin(local.z*.541)+.038*chip;
            float partSide=smoothstep(1.71,5.13,local.x)*smoothstep(-10.871,-6.631,local.z);
            float shorn=partSide*(1.-smoothstep(.103,.916,abs(local.y-partHeight)));
            float taper=partSide*(1.-smoothstep(.38,1.47,abs(local.y-partHeight+1.753)));
            color*=1.-gold*shorn*(.286-.193*comb);
            color+=gold*taper*(1.-comb)*vec3(.013,.011,.009);
            float sideCut=smoothstep(5.19,6.98,abs(local.x))*smoothstep(-1.737,2.567,local.z);
            color*=1.-.516*sideCut*gold*rootLine;
            float peak=exp(-abs(local.y-12.1)*.471)*smoothstep(-1.1,4.,local.z);
            color+=vec3(.019,.021,.026)*peak*(1.-gold)*key;
            color+=.012*chip;
            if(skinOn>.5 && rootLine>.01 && role==23){
                float s=clamp(local.x*.045,-.223,.223);
                vec2 address=vec2(.5+s,.196+.022*abs(s));
                vec3 base=mix(textureLod(tile0,address,3.797).rgb,textureLod(tile1,address,3.797).rgb,tilePhase);
                float rootEdge=mix(.713,.512,gold);
                float fade=clamp(rootLine*upper*1.131,.0,1.);
                color=mix(color,base*(rootEdge+.069*key+.172*chip),fade);
            }
            if(gold>.5){
                float templeEdge=smoothstep(3.48,6.7,abs(local.x))*smoothstep(-3.65,1.983,local.z);
                color*=1.-.279*templeEdge*(1.-comb);
                float buzz=smoothstep(3.8,7.03,abs(local.x))*(1.-smoothstep(7.27,11.25,local.y));
                float dust=.024*chip+.017*sin(57.*local.y+local.z*49.)*(1.-smoothstep(.016,.083,fwidth(local.y)));
                color+=buzz*(1.-comb)*(vec3(.006,.011,.019)+dust);
                float border=smoothstep(.31,.82,comb)*smoothstep(6.8,11.,local.y);
                color*=mix(vec3(1.),vec3(.921,.918,.922),border);
                color+=border*(.024*chip+.028*spec);
            } else if(skinOn>.5){
                // Dither the sparse fringe into the temple. Both the
                // undercoat and short ribbons receive the same contact
                // shadow near the receding corners of the forehead.
                float temple=abs(local.x);
                float blend=smoothstep(1.42,5.86,temple);
                float top=11.613-.014*temple*temple-.249*sin(local.x*.79);
                top-=3.875*smoothstep(4.29,7.957,temple);
                float taper=1.-smoothstep(top-1.23,top+.731,local.y-.083*chip);
                float slope=1.-smoothstep(5.113,9.387,local.y);
                float margin=smoothstep(-4.299,.757,local.z);
                float mixIn=taper*margin*(.418+.169*blend)+.193*slope*blend;
                vec2 samplePt=vec2(.5+clamp(local.x*.038,-.192,.192),.2);
                vec3 tint=mix(textureLod(tile0,samplePt,5.07).rgb,textureLod(tile1,samplePt,5.07).rgb,tilePhase);
                tint*=.667+.127*key+.119*chip;
                color=mix(color,tint,min(.688,mixIn*(.851+.491*chip)));
                color*=vec3(.944,.979,1.019);
                color+=vec3(.016,.019,.022)*upper*(.024+.976*gleam*lift);
            }
        }else{
        vec3 tex=texture(portrait,uv,-.28).rgb;
        color=color*tex*(.819+.379*key);
        if(seatNo==4.){
            float crest=.51+.49*smoothstep(2.,13.,local.y);
            color*=vec3(1.179,1.113,1.069);
            color+=crest*vec3(.066,.056,.041)*(.72+.69*key)*diffuse;
        }
        if(seatNo==2.){
            float fringe=smoothstep(6.57,8.51,local.y)*(1.-smoothstep(8.1,11.52,local.y));
            color*=vec3(1.071,.953,.883)*(1.-.384*fringe);
        }
        color+=vec3(.219,.204,.157)*spec*.125;
        color+=rim*(.116+edge*.168)+chip*.011;
        }
    }else if(role==51||role==52){
        bool left=role==51;
        vec2 center=left?eyeHome.xy:eyeHome.zw;
        vec2 delta=local.xy-center-gaze;
        // Broadening of the limbal transition and a shared iris centre
        // prevent a low-resolution plate from erasing one pupil.
        float tilt=clamp(gaze.x*.84,-.747,.747);
        // A common centre is fitted in world units for both eyes. A small
        // vertical offset accounts for corneal depth behind the lid roll.
        // Keep the limbus just behind the upper lid. Foreshortening
        // changes how much of the iris is visible, not its eye height.
        delta.y+=.018-.018*smoothstep(.22,.79,abs(headView.x));
        delta.x+=.067*headView.x;
        delta.x*=1.006+.267*tilt*tilt;
        delta.y*=1.016;
        float r=length(delta);
        float a=atan(delta.y,delta.x);
        float aaf=max(.013,.64*fwidth(r));
        float amb=smoothstep(.0,.45,uv.y)*(1.-smoothstep(.724,1.,uv.y));
        float hood=min(uv.x,1.-uv.x);
        float wet=smoothstep(.0,.223,hood);
        vec3 sclera=mix(vec3(.285,.151,.139),vec3(.453,.448,.421),wet);
        float topLid=smoothstep(-.106,.362,uv.y);
        float tearLid=1.-smoothstep(.791,1.075,uv.y);
        vec3 bed=sclera*(.389+.237*amb+.112*wet+.107*chip)*(.691+.309*topLid*tearLid);
        float fiber=sin(51.*a-.611*sin(r*14.))*.54+cos(85.*a+1.978)*.46;
        float core=smoothstep(.07,.312,r)*(1.-smoothstep(.38,.546,r));
        vec3 iris=vec3(.038,.034,.027)+vec3(.037,.032,.027)*core*(1.+.235*fiber+.45*chip);
        iris*=.89+.15*amb-.11*delta.y;
        iris=mix(vec3(.023,.023,.024),iris,smoothstep(.217-aaf,.219+aaf,r));
        float mask=1.-smoothstep(.538-aaf,.657+aaf,r);
        color=mix(bed,iris,mask)*(.883+.101*key);
        vec2 glint=delta-vec2(-.128,.089);
        vec3 reflection=vec3(.602,.677,.718)*exp(-dot(glint,glint)/(.0059+.224*aaf*aaf));
        color+=reflection;
        glint=delta-vec2(.143,.141);
        color+=vec3(.321,.322,.309)*exp(-dot(glint,glint)/(.00137+.28*aaf*aaf));
        color+=vec3(.116,.143,.151)*pow(max(dot(N,H),0.),61.);
        color*=.84+.16*smoothstep(.05,.212,uv.y);
        if(apertureOn>.5){
            // Same 3D aperture for every observer. Sample only inside the
            // fitted moving lids. Gaze drives the unobserved far eye.
            vec4 plate=sampled(vec2(left?4.:84.,4.)+vec2(71.,37.)*(.5+(uv-.5)*vec2(.949,.947)));
            float trust=smoothstep(.176,.956,plate.a);
            vec3 surface=plate.rgb*(.973+.073*key)+.009*chip;
            surface+=vec3(.033,.046,.056)*pow(max(dot(N,H),0.),74.);
            float use=trust*(1.-.844*offAxis);
            // Out-of-focus silhouettes can project a skin-coloured glint
            // across a whole eye. Give such captures only a colour role.
            float contaminated=smoothstep(.028,.129,surface.r-surface.b);
            use*=1.-.584*contaminated;
            vec3 irisSurface=mix(iris,plate.rgb,.178+.28*use);
            irisSurface=min(irisSurface,vec3(.14,.109,.095));
            irisSurface+=reflection*(.33+.358*offAxis+.129*(1.-trust));
            irisSurface+=vec3(.033,.041,.043)*pow(max(dot(N,H),0.),37.);
            vec3 white=mix(bed,surface,.47+.463*trust);
            white=max(white,bed*(.614-.393*trust));
            vec3 recovered=mix(white,irisSurface,mask);
            color=mix(recovered,surface,.911*use);
            float safety=(1.-smoothstep(.32,.563,r))*(1.-smoothstep(.099,.352,reflection.g));
            color=mix(color,min(color,irisSurface+.046),safety*(.92-.631*use));
            float corners=smoothstep(.0,.26,hood);
            float lidShade=smoothstep(-.126,.289,uv.y);
            float socketAO=(.694+.306*corners)*(.66+.34*lidShade)*(.799+.201*tearLid);
            float glancing=abs(headView.x);
            color*=socketAO*(1.-offAxis*(.176+.161*glancing));
            color+=vec3(.012,.006,.005)*(1.-socketAO);
            float balance=clamp(.592*(1.-use)+.398*contaminated,.0,.961);
            vec3 fallback=mix(bed*.943,iris+.702*reflection,mask)*socketAO;
            color=mix(color,fallback,balance);
            float lowerLine=smoothstep(.802,.982,uv.y);
            color+=vec3(.027,.016,.011)*lowerLine;
            color+=reflection*.294*(1.-.498*use);
            // Sclera rarely exceeds a lit cheek in this compartment. A
            // grazing view needs a darker, slightly cooler indirect bounce.
            float skyLight=smoothstep(.016,.213,bed.g);
            float porcelain=smoothstep(.066,.253,color.g);
            float glintMask=smoothstep(.032,.211,reflection.g);
            vec3 whiteCap=vec3(.315,.327,.342)*(.876+.245*key);
            vec3 rested=mix(color,min(color,whiteCap),porcelain*(1.-glintMask));
            color=mix(color,rested,(.512+.374*skyLight));
            color*=1.-(.093+.113*glancing)*porcelain*(1.-glintMask);
            color+=vec3(.005,.007,.012)*(1.-mask);
            // On clear observations keep the wet highlight and the varying
            // red tint of the tear duct. Fade to the common 3D iris in profile.
            float confident=smoothstep(.237,.812,plate.a)*(1.-offAxis)*(1.-offAxis);
            float towards=1.-.59*smoothstep(.296,.818,abs(headView.x));
            float skinMask=smoothstep(.14,.237,surface.r-surface.b);
            float glimpse=(1.-smoothstep(.37,.828,left?lid.x:lid.y));
            vec3 pupilLight=min(surface*.936,vec3(.459,.521,.54))*(.962+.071*key);
            pupilLight+=vec3(.101,.098,.091)*pow(clamp(dot(N,H),0.,1.),61.)*glimpse;
            color=mix(color,pupilLight,confident*towards*(1.-skinMask*.812)*.449);
            color+=reflection*(.092+.219*use)*glimpse;
            // A view through a blurred, oblique original exposure may
            // contain only sclera. A pupil in the live view still occludes
            // the diffuse light. Never put a second pupil beside it.
            float pupil=(1.-smoothstep(.263,.47,r))*glimpse;
            float oblique=max(offAxis,.75*smoothstep(.31,.76,abs(headView.x)));
            vec3 focusIris=iris+.084*min(plate.rgb,vec3(.291))+.932*reflection;
            color=mix(color,min(color,focusIris+.012)+.083*reflection,pupil*(.26+.71*oblique));
            if(withSpecs>.5){
                // Retain the iris behind the lens in oblique views. The
                // small blue glint belongs to glass, not the whole eye.
                float shade=smoothstep(.49,.727,r)*(.33+.67*wet);
                vec3 slope=bed*vec3(.93,.969,.991)*(.677+.231*socketAO);
                color=mix(color,max(color,slope),shade*.381);
                color+=vec3(.006,.011,.017)+reflection*.219*glimpse;
            }
            color*=.81+.166*glimpse;
            observed=trust;
        }
    }else if(role==53){
        color*=.883+.221*key;
        color+=.012*spec;
    }else if(role==54){
        float lightInside=smoothstep(.104,.88,jaw)*(.38+.62*smoothstep(.04,.596,nv));
        color*=.167+lightInside*(.362+.121*key+.137*smoothstep(3.61,5.39,local.z));
        color+=vec3(.036,.016,.008);
        color+=.016*spec;
    }else if(role==55){
        color*=.904+.25*key;
    }else if(role==56){
        color*=.863+.127*key;
        color+=.129*spec;
    }else if(role==57||role==58){
        float mid=sin(uv.x*3.1415926);
        float distanceFromLid=uv.y;
        float wet=pow(max(.0,dot(N,H)),84.);
        vec3 tissue=mix(vec3(.273,.148,.113),vec3(.147,.072,.055),mid);
        if(role==57){
            color=mix(vec3(.191,.104,.091),vec3(.078,.058,.045),mid);
            color*=.977-.327*distanceFromLid;
        }else{
            color=mix(vec3(.312,.194,.152),tissue,distanceFromLid);
            color+=.14*wet;
        }
        color*=.84+.259*key;
    }else if(role>=30){
        float weave=relief(local);
        float twill=meshWeave(local);
        float root=max(dot(N,vec3(0.,.9,.435)),0.);
        float warm=max(0.,dot(N,normalize(vec3(.79,.202,.463))));
        float radiosity=clamp(.6+.46*(N.y+.2),0.,1.);
        float crossLight=max(0.,dot(N,normalize(vec3(-.23,.869,-.378))));
        float skyglow=smoothstep(-.78,.53,N.y);
        float fuzz=pow(1.-nv,3.);
        vec3 keyC=vec3(.446,.431,.384)*key;
        vec3 illum=vec3(.31,.342,.372)+vec3(.121,.122,.113)*skyglow+.086*warm+keyC+vec3(.061,.079,.091)*crossLight;
        float broad=lit*pow(max(.0,dot(N,H)),14.);
        float sheen=max(.0,dot(N,normalize(V+normalize(vec3(.621,.665,-.412)))));
        vec3 backSpec=vec3(.65,.76,.88)*pow(sheen,29.);
        vec3 tex=texture(costume,uv,-.22).rgb;
        if(role==30||role==31||role==36||role==35){
            float coarse=(role==36||role==31)?1.:.0;
            float relief=mix(weave,twill,coarse);
            color*=illum*(.972+(.109+coarse*.15)*relief+.038*chip);
            color+=(.023+.012*relief)*broad+(.018+.024*root)*fuzz+.032*backSpec+rim*.031;
            if(role==35){
                float ink=smoothstep(.144,.312,dot(tex,vec3(.33,.43,.24)));
                color*=.156+.844*ink;
            }
            color+=.011*chip;
        }else if(role==32||role==37){
            color*=illum*(1.+.076*chip);
            color+=.038*broad+.125*spec+.138*backSpec+.028*fuzz+rim*.129;
            color+=.057*lit*pow(max(.0,dot(N,H)),154.);
        }else if(role==33){
            color*=illum*(1.+.11*weave+.063*chip);
            color+=.074*broad+.033*spec+.054*backSpec+.045*fuzz+rim*.067;
        }else if(role==34){
            color*=tex*(.769+.38*key+.024*twill);
            color+=.029*broad+.036*spec+.041*backSpec+.017*fuzz;
        }else if(role==38){
            color=(color*1.13+vec3(.081,.117,.136))*(1.+.084*weave);
        }else if(role==39){
            color*=illum*(1.+.049*chip+.056*weave);
            color+=vec3(.16,.032,.024)*edge+.044*broad+.044*backSpec;
        }else if(role==40){
            color*=.75*illum;
            color+=.141*broad+.254*spec+.347*backSpec+.066*fuzz+rim*.169;
        }else{
            color*=wax;
            color+=.023*spec+.014*chip+rim*.094+vec3(.032,.018,.014)*edge;
        }
    }else{
        color*=wax;
        color+=.074*spec+edge*.033+rim*.13;
    }
    if(apertureOn>.5 && (role==53||role==54)){
        float x=clamp((local.x-lipSpan.x)/max(.04,lipSpan.y-lipSpan.x),.0,1.);
        float u=4.+151.*x;
        vec2 bounds=sampled(vec2(u,149.)).rg*5.-7.;
        float y=clamp((bounds.x-local.y)/max(.136,bounds.x-bounds.y),.0,1.);
        vec4 interior=sampled(vec2(u,52.+63.*y));
        float opening=interior.a*smoothstep(.023,.314,jaw);
        float front=smoothstep(2.75,5.18,local.z);
        if(role==54){
            // The upper and lower dental arches are on different jaw frames.
            vec4 band=sampled(vec2(u,diffuse.r>.49?124.:134.));
            vec3 ivory=mix(interior.rgb,band.rgb,.521+.263*offAxis);
            float ends=1.-smoothstep(.967,1.924,abs(local.x))*.366;
            ivory=ivory*(.914+.11*front+.091*key)*ends;
            color=mix(color,ivory,.931*opening);
            color*=1.-offAxis*(.158+.141*(1.-front));
            color*=.644+.23*smoothstep(.0,.137,min(y,1.-y));
            color+=vec3(.018,.009,.007);
            color+=.008*spec;
        }else{
            // Warm reflected light on the inner lip; keep the rear cavity
            // dark so a highlighted tooth never shows through the tongue.
            vec3 bounce=min(interior.rgb,vec3(.195,.091,.092));
            color=mix(color,bounce,opening*(.146+.557*front));
            color+=vec3(.031,.014,.011)*(.72+.28*key);
        }
        observed=opening;
    }
    // Use the same slowly varying incident light across the ear, neck,
    // head, cornea and cloth. Do not expose observed skin a second time.
    if(skinOn>.5){
        float ratio=dermis?.81:(role>=51?.57:.355);
        color+=fillLight*clamp(color*2.58,.0,1.)*((1.-observed)*ratio);
    }
    if(measureMaterial>1.5){
        // Authoring G-buffer. Station and part IDs, plus true surface
        // distance along the optical axis. Never output by the player.
        float piece=(role==23 || role==24)?6.:(role>=30 && role<=41?bodyPart:-1.);
        hit=vec4(float(role),piece,seatNo,dot(point-eye,sightAxis));
        return;
    }
    /* garment-radiance */
    if(diagnostic>.5){
        color=vec3(.492,.542,.561)*wax+(.043+.045*edge)*spec+rim*.236;
    }
    // The sign is a material tag. Geometry depth still comes from gl_FragCoord.
    if(seatNo>.0)dist=max(.005,dot(point-eye,sightAxis));
    hit=vec4(color,measureMaterial>.5 ? float(role)/255. : ((dermis && diagnostic<.5)?-dist:dist));
}
