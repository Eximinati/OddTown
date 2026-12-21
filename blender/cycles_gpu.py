"""Cycles on a graphics card (CUDA or OptiX): the render fallback for headless cloud machines such as Google Colab,
where EEVEE often cannot open a display. Picks OptiX, then CUDA, then the processor, and says which it used.

    import cycles_gpu; cycles_gpu.use(scene, samples)      or ODDTOWN_ENGINE=gpu for the render tools
"""
import bpy


def use(scene, samples=32):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    chosen = "NONE"
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            cards = [d for d in prefs.devices if d.type == kind]
        except Exception:
            cards = []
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
    names = [d.name for d in prefs.devices if d.use and d.type == chosen] if chosen != "NONE" else []
    print("cycles_gpu: device %s (%s: %s), %d samples" % (scene.cycles.device, chosen, ", ".join(names) or "processor",
                                                          scene.cycles.samples))
    return chosen
