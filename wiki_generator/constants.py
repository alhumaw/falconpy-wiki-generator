"""Shared constants for wiki generation — badges, logos, templates."""

# CrowdStrike logo (base64 PNG) used in scope and sample badges across all wiki pages
CROWDSTRIKE_LOGO_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAABIAAAAOCAYAAAAi2ky3AAABhWlDQ1BJQ0MgcHJvZmlsZQAAKJF9"
    "kT1Iw1AUhU9TpaIVBzuIOGSoDmJBVEQ3rUIRKoRaoVUHk5f+CE0akhQXR8G14ODPYtXBxVlXB1dB"
    "EPwBcXNzUnSREu9LCi1ifPB4H+e9c7jvXkColZhmtY0Cmm6bqURczGRXxNAruhAEMI1hmVnGrCQl"
    "4bu+7hHg512MZ/m/+3N1qzmLAQGReIYZpk28Tjy5aRuc94kjrCirxOfEIyYVSPzIdcXjN84FlwWe"
    "GTHTqTniCLFYaGGlhVnR1IgniKOqplO+kPFY5bzFWStVWKNO/sNwTl9e4jrtASSwgEVIEKGggg2U"
    "YCNGp06KhRTdx338/a5fIpdCrg0wcsyjDA2y6wefwe/eWvnxMS8pHAfaXxznYxAI7QL1quN8HztO"
    "/QQIPgNXetNfrgFTn6RXm1r0COjZBi6um5qyB1zuAH1PhmzKrsTnL+TzwPsZjSkL9N4Cnate3xr3"
    "OH0A0tSr5A1wcAgMFSh7zeffHa19+/dNo38/hq9yr+iELI0AAAAGYktHRAAAAAAAAPlDu38AAAAJ"
    "cEhZcwAACxMAAAsTAQCanBgAAAAHdElNRQflDAsTByz7Va2cAAAAGXRFWHRDb21tZW50AENyZWF0ZW"
    "Qgd2l0aCBHSU1QV4EOFwAAAYBJREFUKM+lkjFIlVEYht/zn3sFkYYUyUnIRcemhCtCU6JQOLiI"
    "U+QeJEQg6BBIm0s4RBCBLjq5OEvgJC1uOniJhivesLx17/97/vO9b4NK4g25157hfHCGB773/cA0"
    "HZIEAKiMj+LWiOxljG/i96pnCFP58XHnrWX2+9cj0dYl9Yu2FE9/9rXrcAAgs2eSyiBfOe/XRD50"
    "3h/CuffOubQVUXL+Jh9BllzBbyJJBgDclVkO4Kukd8zzkXJbeUljIldFTstsmSHM6S81ma2KfPKl"
    "FdkGAMY4wzx/bbXapMy21My+YizdKNq5mDzLkrxafSxySFKjSWX2oTmjKzz4vN0r2lOFcL/Q3V0/"
    "mX95ILMXTTGYVfaut/aP2+oCMAvnZgCcsF5fcR0dg65YHAdwB+QApADvu0AuOe/ftlJAD7Nsgmm6"
    "yBjDtfWORJZlNtFyo/lR5Z7MyheKA5ktSur7sTAHazSG27pehjAiaVfkN8b4XFIJ/wOzbOx07VNRU"
    "uHy7w98CzCcGPyWywAAAABJRU5ErkJggg=="
)

# Page-level assets
CS_LOGO_URL = "https://raw.githubusercontent.com/CrowdStrike/falconpy/main/docs/asset/cs-logo.png"

SUBREDDIT_BADGE = (
    "[![CrowdStrike Subreddit]"
    "(https://img.shields.io/badge/-r%2Fcrowdstrike-white?logo=reddit&labelColor=gray"
    "&link=https%3A%2F%2Freddit.com%2Fr%2Fcrowdstrike)]"
    "(https://reddit.com/r/crowdstrike)"
)

# HTTP method badges
HTTP_METHOD_BADGES = {
    "GET": "![GET](https://img.shields.io/badge/-GET-green)",
    "POST": "![POST](https://img.shields.io/badge/-POST-blue)",
    "PATCH": "![PATCH](https://img.shields.io/badge/-PATCH-af0)",
    "PUT": "![PUT](https://img.shields.io/badge/-PUT-orange)",
    "DELETE": "![DELETE](https://img.shields.io/badge/-DELETE-red)",
}

# Parameter support badges
SERVICE_BADGE_YES = "![Service Class Support](https://img.shields.io/badge/-Yes-green)"
SERVICE_BADGE_NO = "![No Service Class Support](https://img.shields.io/badge/-No-red)"
UBER_BADGE_YES = "![Uber Class Support](https://img.shields.io/badge/-Yes-green)"
UBER_BADGE_NO = "![No Uber Class Support](https://img.shields.io/badge/-No-inactive)"
UBER_BADGE_REQUIRED = "![Uber Class Support](https://img.shields.io/badge/-Required-red)"

# Page-level support badges
UBER_CLASS_SUPPORT_BADGE = (
    "![Uber class support]"
    "(https://img.shields.io/badge/Uber%20class%20support-%E2%9C%93%20Yes-green)"
)
SERVICE_CLASS_SUPPORT_BADGE = (
    "![Service class support]"
    "(https://img.shields.io/badge/Service%20class%20support-%E2%9C%93%20Yes-green.svg)"
)

VERSION_BADGE_URL = "https://img.shields.io/endpoint?url=https%3A%2F%2Ffalconpy.io%2F_version.json"

# Credential warning block
CREDENTIAL_WARNING = """\
#### Passing credentials
> **WARNING**
>
> `client_id` and `client_secret` are keyword arguments that contain your CrowdStrike API credentials. Please note that all examples below do not hard code these values. (These values are ingested as strings.)
>
> CrowdStrike does **_not_** recommend hard coding API credentials or customer identifiers within source code."""


def scope_badge(scope_str: str) -> str:
    """Generate a scope badge from a raw scope string like 'devices:read'.

    Transforms:
        'devices:read'  -> label='Devices', permission='READ', color='red'
        'devices:write' -> label='Devices', permission='WRITE', color='maroon'
    """
    name, permission = scope_str.rsplit(":", 1)
    # cloud-security-policies -> Cloud_Security_Policies
    label = name.replace("-", "_").title().replace(" ", "_")
    perm_upper = permission.upper()
    color = "red" if perm_upper == "READ" else "maroon"
    return (
        f"![{scope_str}](https://img.shields.io/badge/"
        f"{label}-{perm_upper}-{color}"
        f"?style=for-the-badge"
        f"&logo=data:image/png;base64,{CROWDSTRIKE_LOGO_BASE64})"
    )


def param_badge(badge_md: str) -> str:
    """Wrap a badge in the img-width-20 style used by newer wiki files."""
    return f"<img width=\"20\"><BR/>{badge_md}<BR/><img width=\"20\">"
