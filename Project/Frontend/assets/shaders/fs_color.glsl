#version 300 es
precision highp float;

in vec3 v_normal;
in vec3 v_surfaceToLight;
in vec3 v_surfaceToView;
in vec4 v_color;

// Scene uniforms
uniform vec4 u_ambientLight;
uniform vec4 u_diffuseLight;
uniform vec4 u_specularLight;

// Model uniform
uniform float u_shininess;

in vec2 v_texCoord;
uniform sampler2D u_texture;

#define MAX_LIGHTS 64

in vec3 v_worldPos;

in vec3 v_emissive;
in float v_lightMask;
uniform vec3 u_signalColor;
uniform float u_useSignal;

uniform int u_numLights;
uniform vec3 u_lightPos[MAX_LIGHTS];
uniform vec3 u_lightColor[MAX_LIGHTS];
uniform float u_lightRadius[MAX_LIGHTS];

out vec4 outColor;

void main() {
    vec3 normal = normalize(v_normal);

    vec3 surfToLightDirection = normalize(v_surfaceToLight);
    vec3 surfToViewDirection = normalize(v_surfaceToView);

    vec4 textureColor = texture(u_texture, v_texCoord) * v_color;

    vec4 ambientColor = u_ambientLight * textureColor;

    float diffuse = max(dot(normal, surfToLightDirection), 0.0);

    vec4 diffuseColor = diffuse * textureColor * u_diffuseLight;

    // TODO 3: Reflection vector
    vec3 reflectionVector = reflect(-surfToLightDirection, normal);

    // TODO 4: Specular term (Blinn-Phong)
    float specular = 0.0;

    float viewDot = max(dot(normal, surfToViewDirection), 0.0);

    if (diffuse > 0.0 && viewDot > 0.0) {
        vec3 halfVector = surfToLightDirection + surfToViewDirection;

        float halfVectorLength = length(halfVector);

        if (halfVectorLength > 0.0001) {
            halfVector = halfVector / halfVectorLength;

            float specularDot = max(dot(normal, halfVector), 0.0);

            float shininess = max(u_shininess, 1.0);

            specular = pow(specularDot, shininess);
        }
    }


    // White specular highlight
    vec4 specularColor = specular * vec4(1.0) * u_specularLight;

    // Point lights found in the models (windows, street lamps, traffic lights)
    vec3 pointLights = vec3(0.0);
    for (int i = 0; i < MAX_LIGHTS; i++) {
        if (i >= u_numLights) break;

        vec3 toLight = u_lightPos[i] - v_worldPos;
        float dist = length(toLight);
        if (dist > u_lightRadius[i]) continue;

        float falloff = 1.0 - dist / u_lightRadius[i];
        float att = falloff * falloff;
        float d = max(dot(normal, normalize(toLight)), 0.0);

        pointLights += u_lightColor[i] * d * att * textureColor.rgb;
    }

    // Parts with the yellow material look "turned on" regardless of lighting
    vec3 emissive = (u_useSignal > 0.5 && v_lightMask > 0.5) ? u_signalColor : v_emissive;


    // TODO 5: Final color
    vec3 hdr = (ambientColor + diffuseColor + specularColor).rgb + pointLights + emissive;

    // Exposure: lower it to darken the whole scene
    hdr *= 1.0;

    // Reinhard: 0 -> 0, 1 -> 0.5, large values -> close to 1 (never exceeds it)
    vec3 mapped = hdr / (1.0 + hdr);

    outColor = vec4(mapped, 1.0);

    // Traffic light eyes: show only the signal color, ignoring the original material
    bool signalEye = u_useSignal > 0.5 && v_lightMask > 0.5;
    if (signalEye) {
        outColor = vec4(clamp(u_signalColor, 0.0, 1.0), 1.0);
    }
}