import android.content.Context;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.content.res.AssetManager;
import android.content.res.Resources;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Path;
import android.graphics.drawable.AdaptiveIconDrawable;
import android.graphics.drawable.Drawable;
import android.os.Looper;
import android.util.Base64;
import android.util.DisplayMetrics;

import java.io.ByteArrayOutputStream;
import java.lang.reflect.Method;
import java.util.HashSet;
import java.util.Set;

/**
 * Prints every launchable app of the device, one per line:
 * package TAB system(0/1) TAB base64(name) TAB base64(PNG icon)
 *
 * Run with app_process as the adb shell user. Nothing is installed.
 */
public final class AppIcons {
    public static void main(String[] args) throws Exception {
        int size = args.length > 0 ? Integer.parseInt(args[0]) : 96;

        Looper.prepareMainLooper();
        // There is no application here, so borrow the system context
        Class<?> activityThread = Class.forName("android.app.ActivityThread");
        Object thread = activityThread.getMethod("systemMain").invoke(null);
        Context context = (Context) activityThread.getMethod("getSystemContext").invoke(thread);
        PackageManager pm = context.getPackageManager();

        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        Set<String> seen = new HashSet<>();
        for (ResolveInfo info : pm.queryIntentActivities(launcher, 0)) {
            ApplicationInfo app = info.activityInfo.applicationInfo;
            if (!seen.add(app.packageName)) {
                continue;
            }
            String name = app.loadLabel(pm).toString();
            boolean system = (app.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
            System.out.println(app.packageName + "\t" + (system ? 1 : 0) + "\t"
                    + encode(name.getBytes("UTF-8")) + "\t" + icon(app, info.getIconResource(), pm, size));
        }
        System.out.flush();
        System.exit(0);
    }

    /**
     * Load from the app's own files. PackageManager.loadIcon() falls back to the
     * generic robot for many apps in a process like this one.
     */
    private static Drawable fromApk(ApplicationInfo app, int icon) throws Exception {
        AssetManager assets = AssetManager.class.getConstructor().newInstance();
        Method addAssetPath = AssetManager.class.getMethod("addAssetPath", String.class);
        addAssetPath.invoke(assets, app.sourceDir);
        if (app.splitSourceDirs != null) {
            for (String split : app.splitSourceDirs) {
                addAssetPath.invoke(assets, split);
            }
        }
        Resources system = Resources.getSystem();
        Resources resources = new Resources(assets, system.getDisplayMetrics(),
                system.getConfiguration());
        return resources.getDrawableForDensity(icon, DisplayMetrics.DENSITY_XXHIGH, null);
    }

    private static String icon(ApplicationInfo app, int icon, PackageManager pm, int size) {
        try {
            Drawable drawable;
            try {
                drawable = fromApk(app, icon);
            } catch (Exception e) {
                drawable = app.loadIcon(pm);
            }
            Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(bitmap);
            if (drawable instanceof AdaptiveIconDrawable) {
                // Round the corners the same way for every adaptive icon
                Path mask = new Path();
                mask.addRoundRect(0, 0, size, size, size * 0.22f, size * 0.22f,
                        Path.Direction.CW);
                canvas.clipPath(mask);
                AdaptiveIconDrawable adaptive = (AdaptiveIconDrawable) drawable;
                // The layers are 1.5 times the visible size
                int extra = size / 4;
                for (Drawable layer : new Drawable[] {
                        adaptive.getBackground(), adaptive.getForeground()}) {
                    if (layer != null) {
                        layer.setBounds(-extra, -extra, size + extra, size + extra);
                        layer.draw(canvas);
                    }
                }
            } else {
                drawable.setBounds(0, 0, size, size);
                drawable.draw(canvas);
            }
            ByteArrayOutputStream png = new ByteArrayOutputStream();
            bitmap.compress(Bitmap.CompressFormat.PNG, 100, png);
            return encode(png.toByteArray());
        } catch (Exception e) {
            System.err.println(app.packageName + ": " + e);
            return "";
        }
    }

    private static String encode(byte[] data) {
        return Base64.encodeToString(data, Base64.NO_WRAP);
    }
}
