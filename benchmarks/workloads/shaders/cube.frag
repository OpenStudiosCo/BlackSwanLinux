in vec3 vHsl;
in vec3 vNormal;
uniform float lit;
uniform int complexity;
uniform float time;
out vec4 colour;

void main() {
    vec3 hsl = vec3(fract(vHsl.x), vHsl.yz);
    // Optional extra per-pixel work for scaling the workload.
    float warp = 0.0;
    for (int i = 0; i < complexity; ++i) {
        float k = float(i) + 1.0;
        warp += sin(hsl.x * k * 3.0 + hsl.z * 5.0 + warp + time) / k;
    }
    hsl.x = fract(hsl.x + 0.05 * warp);
    vec3 rgb = hslToRgb(hsl);
    vec3 light = normalize(vec3(0.4, 0.8, 0.5));
    float shade = 0.25 + 0.75 * max(dot(normalize(vNormal), light), 0.0);
    colour = vec4(rgb * mix(1.0, shade, lit), 1.0);
}
