package me.adryh.veicoli;

/** Fisica pura (senza Bukkit): usata dal plugin e dalle anteprime. Unita': blocchi e tick. */
public final class Fisica {
    public double vx, vz;          // velocita' nel mondo
    public double yaw;             // gradi, come Minecraft
    public double steer;           // gradi, positivo = destra
    public double pitch, roll;     // radianti: pitch+ = muso su, roll+ = lato destro giu'
    public double spin;            // rotazione ruote (radianti)
    public double speed;           // velocita' longitudinale
    public double salita;          // velocita' verticale (aerei ed elicotteri)
    public boolean drifting, burnout;
    /** 1 = gomme e freni nuovi; si abbassano con l'usura. */
    public double aderenza = 1, frenata = 1;
    private double pitchVel, rollVel, lastSpeed;
    private boolean retro;
    private double gas, freno;     // pedali 0..1: si premono e si rilasciano gradualmente
    private double imbardata;      // velocita' di rotazione, con la sua inerzia
    private double presaPosteriore = 1;   // 1 = gomme dietro attaccate
    private int fermoDa;           // tick passati da fermi, per inserire la retro

    /** 1 blocco = 1 metro, 20 tick al secondo: km/h -> blocchi per tick. */
    public static final double KMH = 1.0 / 72.0;
    /** Aderenza e frenata in blocchi/tick^2 (0.025 = 1 g). */
    private static final double GRIP = 0.066, FRENO = 0.03;
    /** Quanto sterzano in piu' rispetto al valore "sterzo" di veicoli.yml. */
    private static final double AGILITA = 1.7;

    /** Accelerazione (blocchi/tick^2) che porta da 0 a 100 km/h in "scatto" secondi con la curva usata in tick(). */
    public static double accelerazione(double kmh, double scatto) {
        double max = kmh * KMH, meta = Math.min(100, kmh * 0.9) * KMH, k = Math.sqrt(0.6);
        double x = k * meta / max;
        return max / (k * scatto * 20) * 0.5 * Math.log((1 + x) / (1 - x));
    }

    public double maxSpeed, accel;
    public final double maxSteer, wheelBase, wheelRadius;
    public final boolean bike;

    public Fisica(double maxSpeed, double accel, double maxSteer, double wheelBase, double wheelRadius, boolean bike) {
        this.maxSpeed = maxSpeed; this.accel = accel; this.maxSteer = maxSteer;
        this.wheelBase = wheelBase; this.wheelRadius = wheelRadius; this.bike = bike;
    }

    public void tick(boolean w, boolean s, boolean a, boolean d, boolean space) {
        double r = Math.toRadians(yaw);
        double vf = vx * -Math.sin(r) + vz * Math.cos(r);
        burnout = space && w && Math.abs(vf) < 0.12;
        // retromarcia: solo dopo essersi fermati un attimo, come col cambio vero
        fermoDa = Math.abs(vf) < 0.01 ? fermoDa + 1 : 0;
        boolean indietro = s && (vf < -0.01 || fermoDa > 6);
        boolean frena = (s && vf > 0.01) || (w && vf < -0.01);
        gas = clamp(gas + ((w && vf >= -0.01) || indietro ? 0.16 : -0.3), 0, 1);
        freno = clamp(freno + (frena ? 0.22 : -0.4), 0, 1);

        if (burnout) {
            vf *= 0.8;
        } else if (frena) {
            double forza = (FRENO * (0.35 + 0.65 * freno)) * (bike ? 0.9 : 1) * frenata;
            vf = vf > 0 ? Math.max(0, vf - forza) : Math.min(0, vf + forza);
        } else if (w) {
            double ripresa = 1 - 0.6 * Math.pow(Math.max(0, vf) / maxSpeed, 2);
            vf = Math.min(maxSpeed, vf + accel * ripresa * (0.6 + 0.4 * gas));
        } else if (indietro) {
            vf = Math.max(-Math.min(0.3, maxSpeed * 0.2), vf - accel * 0.5 * gas);
        } else {
            // rilascio: attrito delle gomme, aria e freno motore, la macchina scorre
            double attrito = 0.0012 + 0.0004 * vf * vf;
            vf = Math.copySign(Math.max(0, Math.abs(vf) - attrito), vf);
        }
        if (space && !burnout) vf = Math.copySign(Math.max(0, Math.abs(vf) - 0.006), vf);

        double ratio = Math.min(1, Math.abs(vf) / maxSpeed);
        double input = (d ? 1 : 0) - (a ? 1 : 0);
        double target = input * maxSteer * AGILITA * (space ? 1.0 : 1.0 - 0.4 * ratio);
        // il volante gira piano quando si sterza e torna dritto un po' piu' in fretta
        double passo = Math.abs(target) > Math.abs(steer) && target * steer >= 0 ? 7.5 : 11;
        steer += clamp(target - steer, -passo, passo);

        // in derapata conta la velocita' totale, non solo quella lungo il muso
        // il verso di marcia si decide prima di tirare il freno, cosi' in testacoda lo sterzo non sfarfalla
        if (!space) retro = vf < -0.02;
        double giro = space ? (retro ? -1 : 1) * Math.min(maxSpeed, Math.hypot(vf, lateral(r))) : vf;
        double yawRate = giro / wheelBase * Math.tan(Math.toRadians(steer));   // modello a bicicletta
        if (space) yawRate *= 1.2;
        // oltre il limite delle gomme la curva si allarga (sottosterzo), come un'auto vera
        double limite = Math.min(Math.toRadians(space ? 9 : 11), GRIP * aderenza * (space ? 1.8 : 1) / Math.max(0.01, Math.abs(giro)));
        yawRate = clamp(yawRate, -limite, limite);
        imbardata += (yawRate - imbardata) * (space ? 0.35 : 0.6);            // il peso non cambia direzione di colpo
        if (Math.abs(vf) < 0.01 && !space) imbardata = 0;
        yawRate = imbardata;

        // la velocita' laterale e' quella "vecchia" rispetto alla nuova direzione: e' lei la sgommata
        double oldVx = -Math.sin(r) * vf + lateral(r) * -Math.cos(r);
        double oldVz = Math.cos(r) * vf + lateral(r) * -Math.sin(r);
        yaw += Math.toDegrees(yawRate);
        double n = Math.toRadians(yaw);
        double nf = oldVx * -Math.sin(n) + oldVz * Math.cos(n);
        double nl = oldVx * -Math.cos(n) + oldVz * -Math.sin(n);
        // lasciato il freno a mano le gomme riprendono aderenza poco alla volta
        presaPosteriore = space ? Math.max(0, presaPosteriore - 0.2) : Math.min(1, presaPosteriore + 0.05);
        nl *= 0.95 - 0.6 * presaPosteriore;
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
        double rollTarget = bike ? clamp(yawRate * speed * 700, -28, 28) : clamp(-yawRate * speed * 85, -3.2, 3.2);
        pitchVel = (pitchVel + (Math.toRadians(pitchTarget) - pitch) * 0.22) * 0.68;
        rollVel = (rollVel + (Math.toRadians(rollTarget) - roll) * 0.18) * 0.66;
        pitch += pitchVel;
        roll += rollVel;

        // limite di rotazione per tick, altrimenti le ruote sembrano girare al contrario
        spin += burnout ? 0.36 : clamp(speed / wheelRadius, -0.36, 0.36);
    }

    // ------------------------------------------------------------------ acqua e aria

    /** Barca: spinta lenta, scivola in curva, sterza solo se si muove. */
    public void tickBarca(boolean w, boolean s, boolean a, boolean d) {
        if (w) speed = Math.min(maxSpeed, speed + accel);
        else if (s) speed = Math.max(-maxSpeed * 0.25, speed - accel * 1.2);
        else speed *= 0.975;
        double input = (d ? 1 : 0) - (a ? 1 : 0);
        steer += clamp(input * 30 - steer, -4, 4);
        yaw += steer / 30 * 3.0 * clamp(speed / 0.25, -1, 1);
        segui(0.12);
        assetto(speed / maxSpeed * 0.07, input * speed / maxSpeed * 0.12);
    }

    /** Elicottero: W/S avanti e indietro, A/D gira sul posto, su/giu' cambiano quota. */
    public void tickElicottero(boolean w, boolean s, boolean a, boolean d, boolean su, boolean giu) {
        double meta = w ? maxSpeed : s ? -maxSpeed * 0.35 : 0;
        speed += clamp(meta - speed, -accel * 1.4, accel);
        double input = (d ? 1 : 0) - (a ? 1 : 0);
        steer += clamp(input * 30 - steer, -5, 5);
        yaw += steer / 30 * 3.5;
        salita += clamp((su ? 0.35 : giu ? -0.3 : 0) - salita, -0.035, 0.035);
        segui(0.2);
        assetto(-speed / maxSpeed * 0.17, input * 0.12);
    }

    /** Aereo: si decolla solo con abbastanza velocita'; sotto lo stallo perde quota. */
    public void tickAereo(boolean w, boolean s, boolean a, boolean d, boolean su, boolean giu, boolean inAria) {
        double decollo = maxSpeed * 0.45;
        if (w) speed = Math.min(maxSpeed, speed + accel);
        else if (s) speed = Math.max(0, speed - accel * 1.6);
        else speed = inAria ? Math.max(0, speed - 0.0015) : speed * 0.985;
        double input = (d ? 1 : 0) - (a ? 1 : 0);
        steer += clamp(input * 30 - steer, -4, 4);
        yaw += steer / 30 * (inAria ? 2.2 : 2.5 * clamp(speed / 0.3, 0, 1));
        double meta = 0;
        if (su && speed >= decollo) meta = 0.32;
        else if (inAria) meta = speed < decollo ? -0.2 : giu ? -0.3 : 0;
        salita += clamp(meta - salita, -0.03, 0.03);
        segui(1);
        assetto(inAria ? salita * 0.9 : 0, inAria ? input * 0.4 : 0);
    }

    private void segui(double presa) {
        double r = Math.toRadians(yaw);
        vx += (-Math.sin(r) * speed - vx) * presa;
        vz += (Math.cos(r) * speed - vz) * presa;
        drifting = burnout = false;
    }

    private void assetto(double p, double r) {
        pitch += (p - pitch) * 0.15;
        roll += (r - roll) * 0.15;
    }

    private double lateral(double r) {
        return vx * -Math.cos(r) + vz * -Math.sin(r);
    }

    public void stop(double bounce) {
        vx *= -bounce; vz *= -bounce; speed *= -bounce; lastSpeed = speed;
        gas = 0; imbardata = 0;
    }

    static double clamp(double v, double min, double max) {
        return Math.max(min, Math.min(max, v));
    }
}
