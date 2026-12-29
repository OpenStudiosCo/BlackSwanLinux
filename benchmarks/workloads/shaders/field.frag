in vec2 uv;
uniform float time;
uniform int complexity;
uniform float aspect;
out vec4 colour;

void main() {
    vec2 p = (uv - 0.5) * vec2(aspect, 1.0) * 3.0;
    vec2 q = p;
    float energy = 0.0;
    // Feedback loop: each step depends on the previous one.
    for (int i = 0; i < complexity; ++i) {
        float k = float(i % 16) + 1.0;
        q = vec2(sin(q.y * 1.3 + q.x + time * 0.2 + k), cos(q.x * 1.1 - q.y + k * 0.7));
        q += p * (0.5 / k);
        energy += dot(q, q) * 0.25;
    }
    float e = energy / float(max(complexity, 1));
    float h = 0.5 + 0.5 * sin(e * 6.0 + p.x * 2.0 + q.y * 1.5 + time * 0.2);
    vec3 hsl = vec3(fract(h * 0.8 + time * 0.03), 0.8, clamp(0.35 + 0.25 * q.x + 0.2 * sin(e * 4.0), 0.1, 0.85));
    colour = vec4(hslToRgb(hsl), 1.0);
}
