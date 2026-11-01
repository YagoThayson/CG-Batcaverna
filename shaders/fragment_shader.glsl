#version 330 core
in vec3 FragPos;
in vec3 Normal;
in vec2 UV;

uniform vec3 objectColor;
uniform vec3 lightDir;
uniform vec3 viewPos;
uniform vec3 pointLightPos;
uniform vec3 pointLightColor;
uniform float pointLightIntensity;
uniform vec3 emissiveColor;
uniform sampler2D tex;
uniform int useTexture;
uniform vec2 uvScale;

out vec4 FragColor;

void main()
{
    vec3 n = normalize(Normal);
    vec3 base = objectColor;

    if (useTexture == 1)
        base *= texture(tex, UV * uvScale).rgb;

    vec3 viewDirection = normalize(viewPos - FragPos);

    vec3 directionalDirection = normalize(-lightDir);
    float directionalDiffuse = max(dot(n, directionalDirection), 0.0);
    vec3 directionalReflect = reflect(-directionalDirection, n);
    float directionalSpecular = pow(max(dot(viewDirection, directionalReflect), 0.0), 32.0);

    vec3 toPointLight = pointLightPos - FragPos;
    float distanceToLight = length(toPointLight);
    vec3 pointDirection = normalize(toPointLight);

    float pointDiffuse = max(dot(n, pointDirection), 0.0);
    vec3 pointReflect = reflect(-pointDirection, n);
    float pointSpecular = pow(max(dot(viewDirection, pointReflect), 0.0), 48.0);

    float attenuation = 1.0 / (
        1.0 + 0.09 * distanceToLight
        + 0.032 * distanceToLight * distanceToLight
    );

    vec3 ambient = base * 0.22;
    vec3 directional = base * (0.50 * directionalDiffuse)
                     + vec3(0.12) * directionalSpecular;

    vec3 point = (
        base * (0.85 * pointDiffuse)
        + vec3(0.45) * pointSpecular
    ) * pointLightColor * pointLightIntensity * attenuation;

    vec3 result = ambient + directional + point + emissiveColor;
    FragColor = vec4(result, 1.0);
}
