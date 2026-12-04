#version 300 es
precision highp float;

in float v_fade;
uniform float u_opacity;
out vec4 outColor;

void main() {
    // Soft round flake instead of a square point
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;

    float a = smoothstep(0.5, 0.1, d) * u_opacity * v_fade;

    // Premultiplied alpha (the canvas expects it)
    outColor = vec4(vec3(1.0) * a, a);
}