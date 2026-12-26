package io.github.pacifaist.waithard;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;

/**
 * Tells Android and the person that a friend is there or on the way. Without this, Android takes the microphone
 * away as soon as the person looks at another app, and stops the page while they send the link to somebody.
 */
public final class CallService extends Service {
    private static final String CHANNEL = "room";
    private static final int NOTE = 1;

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        try {
            if (Build.VERSION.SDK_INT >= 30) startForeground(NOTE, note(), devices());
            else startForeground(NOTE, note());
        } catch (RuntimeException refused) {
            // Then the room only lasts while it can be seen.
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    private Notification note() {
        NotificationChannel channel =
                new NotificationChannel(CHANNEL, getString(R.string.rooms), NotificationManager.IMPORTANCE_LOW);
        getSystemService(NotificationManager.class).createNotificationChannel(channel);
        Intent back = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.clock)
                .setColor(getColor(R.color.field))
                .setContentTitle(getString(R.string.in_a_room))
                .setContentText(getString(R.string.go_back))
                .setCategory(Notification.CATEGORY_STATUS)
                .setOngoing(true)
                .setShowWhen(false)
                .setContentIntent(PendingIntent.getActivity(this, 0, back, PendingIntent.FLAG_IMMUTABLE))
                .build();
    }

    /** Android wants to know what is used, and refuses what the person has not allowed. */
    private int devices() {
        int devices = 0;
        if (isAllowed(Manifest.permission.RECORD_AUDIO)) devices |= ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE;
        if (isAllowed(Manifest.permission.CAMERA)) devices |= ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA;
        // Three minutes, which is enough to send a link. Older ones don't ask for a reason.
        if (devices == 0 && Build.VERSION.SDK_INT >= 34) devices = ServiceInfo.FOREGROUND_SERVICE_TYPE_SHORT_SERVICE;
        return devices;
    }

    @Override
    public void onTimeout(int id) {
        stopSelf();
    }

    private boolean isAllowed(String permission) {
        return checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
