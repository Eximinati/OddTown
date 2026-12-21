"""Cycles on a graphics card (CUDA or OptiX): the render fallback for headless cloud machines such as Google Colab,
where EEVEE often cannot open a display. Picks OptiX, then CUDA, then the processor, and says which it used.

    import cycles_gpu; cycles_gpu.use(scene, samples)      or ODDTOWN_ENGINE=gpu for the render tools
"""
import bpy


def use(scene, samples=32):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = "NONE"
    tried = []
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            cards = [d for d in prefs.devices if d.type == kind]
            tried.append("%s: %s" % (kind, ", ".join(d.name for d in cards) or "no device"))
        except Exception as e:                       # noqa: BLE001  (a driver or build problem: report it)
            cards = []
            tried.append("%s: %s" % (kind, e))
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            chosen = kind
            break
    scene.cycles.device = "GPU" if chosen != "NONE" else "CPU"
    scene.cycles.samples = max(16, int(samples))
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.use_adaptive_sampling = True
    # speed without changing the picture's content: keep the scene on the card between frames (only what moved is
    # sent again). Denoising stays on OpenImageDenoise (the processor): Blender 3.6's OptiX denoiser fails to start
    # with Colab's current driver ("Failed to create OptiX denoiser"). ODDTOWN_DENOISER=OPTIX tries the card's.
    scene.render.use_persistent_data = True
    import os
    if chosen == "OPTIX" and os.environ.get("ODDTOWN_DENOISER", "OIDN").upper() == "OPTIX":
        try:
            scene.cycles.denoiser = "OPTIX"
        except TypeError:                            # no OptiX denoiser in this build or on this card
            pass
    names = [d.name for d in prefs.devices if d.use and d.type == chosen] if chosen != "NONE" else []
    if chosen == "NONE":
        print("cycles_gpu: no graphics card found (%s)" % "; ".join(tried))
    print("cycles_gpu: device %s (%s: %s), %d samples, denoiser %s, persistent data" % (
        scene.cycles.device, chosen, ", ".join(names) or "processor", scene.cycles.samples, scene.cycles.denoiser))
    return chosen
