package com.jondude.anzu

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothManager
import android.bluetooth.le.AdvertiseCallback
import android.bluetooth.le.AdvertiseData
import android.bluetooth.le.AdvertiseSettings
import android.content.Context
import android.os.ParcelUuid
import android.util.Log
import java.util.UUID

/**
 * A tiny Bluetooth LE "I'm here" signal so DeskGhost on the office Moto can tell
 * when Jon (his Pixel) is at the desk. Low power, not connectable, no data —
 * just a fixed service UUID that DeskGhost scans for.
 */
object DeskBeacon {
    /** Shared with DeskGhost (com.jondude.deskghost.Presence). Don't change one without the other. */
    val UUID_DESK: UUID = UUID.fromString("d35c9405-7a1e-4b0b-a7f1-0a71a5de5c01")

    private var callback: AdvertiseCallback? = null

    @SuppressLint("MissingPermission")
    fun start(ctx: Context) {
        if (callback != null) return
        if (!ctx.has(Manifest.permission.BLUETOOTH_ADVERTISE)) return
        val adapter = ctx.getSystemService(BluetoothManager::class.java)?.adapter ?: return
        if (!adapter.isEnabled) return
        val adv = adapter.bluetoothLeAdvertiser ?: return
        val settings = AdvertiseSettings.Builder()
            .setAdvertiseMode(AdvertiseSettings.ADVERTISE_MODE_LOW_POWER)
            .setTxPowerLevel(AdvertiseSettings.ADVERTISE_TX_POWER_MEDIUM)
            .setConnectable(false)
            .build()
        val data = AdvertiseData.Builder()
            .setIncludeDeviceName(false)
            .addServiceUuid(ParcelUuid(UUID_DESK))
            .build()
        val cb = object : AdvertiseCallback() {
            override fun onStartFailure(errorCode: Int) {
                Log.w("DeskBeacon", "advertise failed $errorCode")
                callback = null
            }
        }
        try {
            adv.startAdvertising(settings, data, cb)
            callback = cb
        } catch (e: Exception) {
            Log.w("DeskBeacon", "advertise error", e)
        }
    }

    @SuppressLint("MissingPermission")
    fun stop(ctx: Context? = null) {
        val cb = callback ?: return
        callback = null
        try {
            val c = ctx ?: com.jondude.anzu.assist.Brain.appContext ?: return
            c.getSystemService(BluetoothManager::class.java)?.adapter?.bluetoothLeAdvertiser?.stopAdvertising(cb)
        } catch (_: Exception) {
        }
    }
}
