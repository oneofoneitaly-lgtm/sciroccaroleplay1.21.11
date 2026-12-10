package me.adryh.veicoli;

/** Fisica pura (senza Bukkit): usata dal plugin e dalle anteprime. Unita': blocchi e tick. */
public final class Fisica {
    public double vx, vz;          // velocita' nel mondo
    public double yaw;             // gradi, come Minecraft
    public double steer;           // gradi, positivo = destra
    public double pitch, roll;     // radianti: pitch+ = muso su, roll+ = lato destro giu'
    public double spin;            // rotazione ruote (radianti)
    public double speed;           // velocita' longitudinale
    public boolean drifting, burnout;
    private double pitchVel, rollVel, lastSpeed;
    private boolean retro;

    /** 1 blocco = 1 metro, 20 tick al secondo: km/h -> blocchi per tick. */
    public static final double KMH = 1.0 / 72.0;
    private static final double GRIP = 0.16, FRENO_MIN = 0.045;

    /** Accelerazione (blocchi/tick^2) che porta da 0 a 100 km/h in "scatto" secondi con la curva usata in tick(). */
    public static double accelerazione(double kmh, double scatto) {
        double max = kmh * KMH, meta = Math.min(100, kmh * 0.9) * KMH, k = Math.sqrt(0.6);
        double x = k * meta / max;
        return max / (k * scatto * 20) * 0.5 * Math.log((1 + x) / (1 - x));
    }

    public final double maxSpeed, accel, maxSteer, wheelBase, wheelRadius;
    public final boolean bike;

    public Fisica(double maxSpeed, double accel, double maxSteer, double wheelBase, double wheelRadius, boolean bike) {
        this.maxSpeed = maxSpeed; this.accel = accel; this.maxSteer = maxSteer;
        this.wheelBase = wheelBase; this.wheelRadius = wheelRadius; this.bike = bike;
    }

    public void tick(boolean w, boolean s, boolean a, boolean d, boolean space) {
        double r = Math.toRadians(yaw);
        double vf = vx * -Math.sin(r) + vz * Math.cos(r);
        double brake = Math.max(accel * 2.4, FRENO_MIN);

        burnout = space && w && Math.abs(vf) < 0.12;
        if (burnout) {
            vf *= 0.8;
        } else if (w) {
            if (vf < -0.01) vf = Math.min(0, vf + brake);
            else vf = Math.min(maxSpeed, vf + accel * (1 - 0.6 * Math.pow(Math.max(0, vf) / maxSpeed, 2)));
        } else if (s) {
            if (vf > 0.02) vf = Math.max(0, vf - brake);
            else vf = Math.max(-Math.min(0.45, maxSpeed * 0.35), vf - accel * 0.7);
        } else {
            vf *= 0.99;
            if (Math.abs(vf) < 0.008) vf = 0;
        }
        if (space && !burnout) vf *= 0.99;

        double ratio = Math.min(1, Math.abs(vf) / maxSpeed);
        double input = (d ? 1 : 0) - (a ? 1 : 0);
        double target = input * maxSteer * (space ? 1.0 : 1.0 - 0.5 * ratio);
        steer += clamp(target - steer, -6, 6);

        // in derapata conta la velocita' totale, non solo quella lungo il muso
        // il verso di marcia si decide prima di tirare il freno, cosi' in testacoda lo sterzo non sfarfalla
        if (!space) retro = vf < -0.02;
        double giro = space ? (retro ? -1 : 1) * Math.min(maxSpeed, Math.hypot(vf, lateral(r))) : vf;
        double yawRate = giro / wheelBase * Math.tan(Math.toRadians(steer));   // modello a bicicletta
        if (space) yawRate *= 1.25;
        // in velocita' la curva si allarga, come un'auto vera
        double limite = Math.min(Math.toRadians(space ? 6 : 7.5), GRIP * (space ? 1.4 : 1) / Math.max(0.01, Math.abs(giro)));
        yawRate = clamp(yawRate, -limite, limite);

        // la velocita' laterale e' quella "vecchia" rispetto alla nuova direzione: e' lei la sgommata
        double oldVx = -Math.sin(r) * vf + lateral(r) * -Math.cos(r);
        double oldVz = Math.cos(r) * vf + lateral(r) * -Math.sin(r);
        yaw += Math.toDegrees(yawRate);
        double n = Math.toRadians(yaw);
        double nf = oldVx * -Math.sin(n) + oldVz * Math.cos(n);
        double nl = oldVx * -Math.cos(n) + oldVz * -Math.sin(n);
        nl *= space ? 0.94 : 0.35;
        // senza freno a mano la velocita' segue il muso senza perdere spinta
        if (!space) nf = Math.copySign(Math.min(maxSpeed, Math.hypot(vf, nl * 0.5)), vf);
        vx = -Math.sin(n) * nf - Math.cos(n) * nl;
        vz = Math.cos(n) * nf - Math.sin(n) * nl;
        speed = nf;
        drifting = (space && Math.abs(nf) > 0.18) || Math.abs(nl) > 0.12;

        // sospensioni: molla smorzata
        double acc = speed - lastSpeed;
        lastSpeed = speed;
        double pitchTarget = clamp(acc / accel * 3.6, -5.5, 4.0);
        if (burnout) pitchTarget = 2.0;
        double rollTarget = bike ? clamp(yawRate * speed * 520, -24, 24) : clamp(-yawRate * speed * 95, -3.2, 3.2);
        pitchVel = (pitchVel + (Math.toRadians(pitchTarget) - pitch) * 0.22) * 0.68;
        rollVel = (rollVel + (Math.toRadians(rollTarget) - roll) * 0.18) * 0.66;
        pitch += pitchVel;
        roll += rollVel;

        // limite di rotazione per tick, altrimenti le ruote sembrano girare al contrario
        spin += burnout ? 0.36 : clamp(speed / wheelRadius, -0.36, 0.36);
    }

    private double lateral(double r) {
        return vx * -Math.cos(r) + vz * -Math.sin(r);
    }

    public void stop(double bounce) {
        vx *= -bounce; vz *= -bounce; speed *= -bounce; lastSpeed = speed;
    }

    static double clamp(double v, double min, double max) {
        return Math.max(min, Math.min(max, v));
    }
}
