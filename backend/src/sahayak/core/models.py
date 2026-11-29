def load_models() -> None:
    from sahayak.auth import models as auth_models
    from sahayak.dialog import models as dialog_models
    from sahayak.forms import models as form_models
    from sahayak.mockgov import models as mockgov_models
    from sahayak.people import models as people_models
    from sahayak.schemes import models as scheme_models

    assert (
        auth_models
        and dialog_models
        and form_models
        and mockgov_models
        and people_models
        and scheme_models
    )
