#version 330 core
in vec3 FragPos;
in vec3 Normal;
in vec2 UV;

uniform vec3 objectColor;
uniform vec3 lightDir;
uniform sampler2D tex;
uniform int useTexture;
uniform vec2 uvScale;

out vec4 FragColor;

void main()
{
    // Iluminação provisória (ambiente + difusa). Phong completo vem depois.
    vec3 n = normalize(Normal);
    float diff = max(dot(n, normalize(-lightDir)), 0.0);
    vec3 base = objectColor;
    if (useTexture == 1)
        base *= texture(tex, UV * uvScale).rgb;

    vec3 color = base * (0.25 + 0.75 * diff);
    FragColor = vec4(color, 1.0);
}
