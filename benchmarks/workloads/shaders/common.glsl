// HSL (each component in 0..1) to RGB.
vec3 hslToRgb(vec3 hsl) {
    vec3 t = clamp(abs(mod(hsl.x * 6.0 + vec3(0.0, 4.0, 2.0), 6.0) - 3.0) - 1.0, 0.0, 1.0);
    float c = (1.0 - abs(2.0 * hsl.z - 1.0)) * hsl.y;
    return hsl.z + c * (t - 0.5);
}
