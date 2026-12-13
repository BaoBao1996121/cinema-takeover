    if(uv.y>=.0 && diagnostic<.5 && sampleCount>.5 && ((role>=30 && role<=41)||role==23||role==24)){
        vec4 patchColor=clothing(V,N);
        float gloss=.056*spec+.018*key+.019*edge;
        float contact=max(.0,dot(N,sun))*(1.-lit);
        vec3 plate=patchColor.rgb*(.993-.159*contact)+.009*chip;
        float attn=.781;
        if(role==23 || role==24){
            plate*=vec3(.965,.967,.963);
            plate+=rim*(.042+.041*edge);
            attn=.669;
            if(seatNo==1.){
                // Skin next to the silhouette cannot recolour a strand.
                float brow=smoothstep(-2.93,2.18,local.z)*(1.-smoothstep(8.5,13.42,local.y));
                float peach=smoothstep(.027,.073,plate.r-plate.b)*smoothstep(.104,.298,plate.r);
                attn*=1.-brow*(.559+.435*peach);
                attn*=1.-.834*peach;
            }
        }else if(role==39){
            plate+=vec3(.051,.012,.009)*edge;
            plate=plate*(.965+.088*key);
            attn=.511;
        }else if(role==41){
            plate=plate*(.963+.077*key);
            plate+=vec3(.021,.011,.007)*spec;
            attn=.745;
        }else if(role==34 || role==35)attn=.391;
        else if(role==32 || role==37 || role==40){
            plate+=vec3(gloss*.747);
            attn=.781;
        }else{
            plate+=.016*meshWeave(local)+.012*spec+.021*rim;
            if(bodyPart==5.)attn=.297;
            else if(bodyPart==1. || bodyPart==3.){
                attn*=bodyPart==3.?.437:.496;
                if(seatNo==2.)attn*=.824;
            }
        }
        float facing=smoothstep(.0,.37,dot(N,V));
        float factor=attn*clamp(patchColor.a,.0,1.)*(.437+.563*facing);
        vec3 delta=plate-color;
        float limit=role==41?.427:role==39?.236:.294;
        if(role==23||role==24)limit=.126;
        if(role==30 || role==31 || role==36)limit=.188;
        color+=clamp(delta,-limit,limit)*factor;
    }
