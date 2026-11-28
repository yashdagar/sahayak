def load_models() -> None:
    from sahayak.auth import models as auth_models
    from sahayak.dialog import models as dialog_models
    from sahayak.forms import models as form_models

    assert auth_models and dialog_models and form_models
