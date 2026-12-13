// Screen bins store 35 bits per active source and 16 x 16 tile. The
// compute and fragment stages share the same storage and row stride.
struct Streak { vec4 tip; vec4 axis; };
layout(std430,binding=0) buffer StreakStorage {
    Streak paths[140];
    vec4 plumes[60];  // tip + radius, tangent + length, fade + brightness + drift
    uvec2 streakMask[];
};
int tileAddress(ivec2 tile,int source){
    int columns=(int(resolution.x)+15)/16;
    return (tile.y*columns+tile.x)*5+source;
}
