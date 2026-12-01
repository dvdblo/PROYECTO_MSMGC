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

    // TODO 5: Final color
    outColor = ambientColor + diffuseColor + specularColor;
}