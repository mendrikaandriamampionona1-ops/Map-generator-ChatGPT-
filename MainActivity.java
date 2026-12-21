package com.pbs2.mapgenerator;

import android.app.Activity;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.View;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.*;

public class MainActivity extends Activity {
    EditText apiKey, origin, destination, terrainWidth;
    TextView status, details;
    Button generate, save;
    JSONObject lastExport;

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(0xFF10251E);
        LinearLayout root = new LinearLayout(this); root.setOrientation(1); root.setPadding(26,26,26,22); root.setBackgroundColor(0xFFF1F5F1);
        ScrollView scroll = new ScrollView(this); LinearLayout content = new LinearLayout(this); content.setOrientation(1); scroll.addView(content);
        TextView brand = new TextView(this); brand.setText("PBS2 MAP GENERATOR"); brand.setTextSize(24); brand.setTypeface(null, Typeface.BOLD); brand.setTextColor(0xFF123D2A); content.addView(brand);
        TextView sub = new TextView(this); sub.setText("Route réelle • Relief • Préparation du terrain 3D"); sub.setTextSize(13); sub.setTextColor(0xFF53645A); sub.setPadding(0,5,0,18); content.addView(sub);
        TextView version = new TextView(this); version.setText("VERSION 0.4  |  LIMITE 600 KM"); version.setTextSize(11); version.setTypeface(null,Typeface.BOLD); version.setTextColor(0xFF18794E); content.addView(version);
        content.addView(label("CLÉ GOOGLE MAPS PLATFORM")); apiKey = field("Colle ta clé API ici"); apiKey.setInputType(129); content.addView(apiKey);
        content.addView(label("DÉPART")); origin = field("Ex. Antananarivo, Madagascar"); content.addView(origin);
        content.addView(label("DESTINATION")); destination = field("Ex. Toamasina, Madagascar"); content.addView(destination);
        content.addView(label("LARGEUR DU TERRAIN (MÈTRES)")); terrainWidth = field("Ex. 500"); terrainWidth.setInputType(2); terrainWidth.setText("500"); content.addView(terrainWidth);
        TextView quality = new TextView(this); quality.setText("QUALITÉ : ULTRA RÉALISTE"); quality.setTextSize(13); quality.setTypeface(null,Typeface.BOLD); quality.setTextColor(0xFF174C35); quality.setPadding(0,18,0,12); content.addView(quality);
        TextView specs = new TextView(this); specs.setText("Route réelle jusqu'à 600 km • Relief longitudinal • Préparation OBJ et bibliothèque 3D"); specs.setTextSize(13); specs.setTextColor(0xFF53645A); content.addView(specs);
        generate = new Button(this); generate.setText("GÉNÉRER ROUTE + RELIEF"); content.addView(generate);
        status = new TextView(this); status.setText("Prêt. Saisis une clé API et un trajet."); status.setTextColor(0xFF254C37); status.setPadding(0,16,0,8); content.addView(status);
        details = new TextView(this); details.setText("Cette version récupère les coordonnées routières et les altitudes. Elle prépare les données du terrain, mais ne produit pas encore une map PBS2 jouable."); details.setTextSize(14); details.setTextColor(0xFF39483F); details.setPadding(0,8,0,16); content.addView(details);
        save = new Button(this); save.setText("EXPORTER LES DONNÉES JSON"); save.setEnabled(false); content.addView(save);
        TextView note = new TextView(this); note.setText("Prérequis : activer Routes API et Elevation API dans Google Cloud. Une facturation/quota peut s'appliquer. La clé est saisie localement et n'est pas intégrée au projet. Vérifie les conditions Google Maps Platform avant de réutiliser ou exporter ces données."); note.setTextSize(12); note.setTextColor(0xFF68736C); note.setPadding(0,22,0,0); content.addView(note);
        root.addView(scroll); setContentView(root);
        generate.setOnClickListener(v -> runRoute()); save.setOnClickListener(v -> saveJson());
    }
    EditText field(String hint){ EditText e=new EditText(this); e.setSingleLine(true); e.setHint(hint); e.setTextSize(15); return e; }
    TextView label(String s){ TextView t=new TextView(this); t.setText(s); t.setTextSize(11); t.setTypeface(null,Typeface.BOLD); t.setTextColor(0xFF526458); t.setPadding(0,12,0,0); return t; }

    void runRoute(){
        String key=apiKey.getText().toString().trim(), a=origin.getText().toString().trim(), b=destination.getText().toString().trim();
        int width; try { width=Integer.parseInt(terrainWidth.getText().toString().trim()); if(width<100||width>5000) throw new Exception(); } catch(Exception e){ status.setText("Largeur invalide : choisis une valeur entre 100 et 5000 mètres."); return; }
        if(key.isEmpty()||a.isEmpty()||b.isEmpty()){ status.setText("Complète la clé API, le départ et la destination."); return; }
        generate.setEnabled(false); save.setEnabled(false); status.setText("Étape 1/2 : récupération de la route…");
        new Thread(() -> { try {
            JSONObject req=new JSONObject(); req.put("origin",new JSONObject().put("address",a)); req.put("destination",new JSONObject().put("address",b)); req.put("travelMode","DRIVE"); req.put("polylineQuality","HIGH_QUALITY"); req.put("polylineEncoding","ENCODED_POLYLINE");
            JSONObject response=post("https://routes.googleapis.com/directions/v2:computeRoutes",key,"routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline",req);
            JSONArray routes=response.optJSONArray("routes"); if(routes==null||routes.length()==0) throw new Exception("Aucun itinéraire trouvé.");
            JSONObject route=routes.getJSONObject(0); long routeDistance=route.optLong("distanceMeters"); if(routeDistance<=0 || routeDistance>600000L) throw new Exception("Route refusée : limite maximale de 600 km réels (distance calculée : "+(routeDistance/1000.0)+" km)."); String encoded=route.getJSONObject("polyline").getString("encodedPolyline"); ArrayList<double[]> all=decode(encoded);
            ArrayList<double[]> samples=sample(all,200); runOnUiThread(() -> status.setText("Étape 2/2 : récupération de " + samples.size() + " altitudes…"));
            JSONArray elevations=getElevations(key,samples); double min=Double.MAX_VALUE,max=-Double.MAX_VALUE; for(int i=0;i<elevations.length();i++){double h=elevations.getJSONObject(i).getDouble("elevation_m");min=Math.min(min,h);max=Math.max(max,h);}
            JSONArray coords=new JSONArray(); for(double[] p:all) coords.put(new JSONArray().put(p[1]).put(p[0]));
            JSONObject out=new JSONObject(); out.put("project","PBS2 Map Generator"); out.put("version","0.4-editor-ready"); out.put("max_route_distance_km",600); out.put("quality_preset","ultra_realiste"); out.put("source_route","Google Routes API"); out.put("source_elevation","Google Elevation API"); out.put("origin",a); out.put("destination",b); out.put("distance_m",route.optLong("distanceMeters")); out.put("duration",route.optString("duration")); out.put("terrain_width_m",width); out.put("route_coordinates_lon_lat",coords); out.put("elevation_samples",elevations); out.put("min_elevation_m",min); out.put("max_elevation_m",max); out.put("elevation_range_m",max-min); out.put("pbs2_compatibility","NOT_VALIDATED"); out.put("notice","Données de préparation uniquement. Ce JSON n'est pas un format de map PBS2. Valider le format cible et les conditions Google Maps Platform avant réutilisation.");
            lastExport=out; final double minElevation=min, maxElevation=max;
            runOnUiThread(() -> { status.setText("Route et altitudes récupérées !"); details.setText("Distance : "+(routeDistance/1000.0)+" km / 600 km maximum\nDurée estimée : "+route.optString("duration")+"\nPoints de route : "+all.size()+"\nÉchantillons d'altitude : "+elevations.length()+"\nAltitude minimale : "+Math.round(minElevation)+" m\nAltitude maximale : "+Math.round(maxElevation)+" m\nDénivelé de l'enveloppe : "+Math.round(maxElevation-minElevation)+" m\nLargeur terrain demandée : "+width+" m\n\nLe profil est prêt pour la prochaine étape : maillage 3D, décor et adaptateur PBS2."); save.setEnabled(true); generate.setEnabled(true); });
        } catch(Exception ex){ runOnUiThread(() -> { status.setText("Erreur : "+ex.getMessage()); generate.setEnabled(true); }); } }).start();
    }
    JSONArray getElevations(String key,ArrayList<double[]> pts)throws Exception{
        JSONArray out=new JSONArray();
        for(int start=0;start<pts.size();start+=80){ int end=Math.min(start+80,pts.size()); StringBuilder loc=new StringBuilder(); for(int i=start;i<end;i++){if(loc.length()>0)loc.append("|");loc.append(pts.get(i)[0]).append(",").append(pts.get(i)[1]);}
            String url="https://maps.googleapis.com/maps/api/elevation/json?locations="+URLEncoder.encode(loc.toString(),"UTF-8")+"&key="+URLEncoder.encode(key,"UTF-8"); JSONObject r=get(url); if(!"OK".equals(r.optString("status"))) throw new Exception("Elevation API : "+r.optString("status")+" "+r.optString("error_message")); JSONArray results=r.getJSONArray("results"); for(int j=0;j<results.length();j++){JSONObject x=results.getJSONObject(j); JSONObject p=new JSONObject(); p.put("lat",x.getJSONObject("location").getDouble("lat")); p.put("lon",x.getJSONObject("location").getDouble("lng")); p.put("elevation_m",x.getDouble("elevation")); p.put("resolution_m",x.optDouble("resolution",0)); out.put(p);}
        } return out;
    }
    JSONObject post(String url,String key,String mask,JSONObject body)throws Exception{ HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection(); c.setRequestMethod("POST"); c.setConnectTimeout(20000); c.setReadTimeout(30000); c.setDoOutput(true); c.setRequestProperty("Content-Type","application/json"); c.setRequestProperty("X-Goog-Api-Key",key); c.setRequestProperty("X-Goog-FieldMask",mask); try(OutputStream os=c.getOutputStream()){os.write(body.toString().getBytes(StandardCharsets.UTF_8));} String s=readResponse(c); return new JSONObject(s); }
    JSONObject get(String url)throws Exception{ HttpURLConnection c=(HttpURLConnection)new URL(url).openConnection(); c.setRequestMethod("GET"); c.setConnectTimeout(20000); c.setReadTimeout(30000); return new JSONObject(readResponse(c)); }
    String readResponse(HttpURLConnection c)throws Exception{ int code=c.getResponseCode(); InputStream is=(code<400)?c.getInputStream():c.getErrorStream(); ByteArrayOutputStream buf=new ByteArrayOutputStream(); byte[] x=new byte[4096]; int n; while((n=is.read(x))>0)buf.write(x,0,n); String s=buf.toString("UTF-8"); c.disconnect(); if(code>=400)throw new Exception("HTTP "+code+" : "+s); return s; }
    ArrayList<double[]> decode(String s){ ArrayList<double[]> out=new ArrayList<>(); int i=0; long lat=0,lon=0; while(i<s.length()){ long[] r=read(s,i); lat+=r[0]; i=(int)r[1]; r=read(s,i); lon+=r[0]; i=(int)r[1]; out.add(new double[]{lat/1e5,lon/1e5}); } return out; }
    long[] read(String s,int i){ long result=0; int shift=0,b; do{b=s.charAt(i++)-63; result|=(long)(b&0x1f)<<shift; shift+=5;}while(b>=0x20); long v=((result&1)!=0)?~(result>>1):(result>>1); return new long[]{v,i}; }
    ArrayList<double[]> sample(ArrayList<double[]> pts,int max){ ArrayList<double[]> s=new ArrayList<>(); if(pts.size()<=max)return pts; for(int i=0;i<max;i++){int idx=(int)Math.round(i*(pts.size()-1.0)/(max-1));s.add(pts.get(idx));}return s; }
    void saveJson(){ if(lastExport==null)return; try{ String name="PBS2_terrain_"+new SimpleDateFormat("yyyyMMdd_HHmm",Locale.US).format(new Date())+".json"; android.content.ContentValues cv=new android.content.ContentValues(); cv.put(android.provider.MediaStore.Downloads.DISPLAY_NAME,name); cv.put(android.provider.MediaStore.Downloads.MIME_TYPE,"application/json"); android.net.Uri uri=getContentResolver().insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI,cv); if(uri==null)throw new Exception("Impossible de créer le fichier."); try(OutputStream os=getContentResolver().openOutputStream(uri)){if(os==null)throw new Exception("Flux d'export indisponible.");os.write(lastExport.toString(2).getBytes(StandardCharsets.UTF_8));} status.setText("Données enregistrées dans Téléchargements : "+name); }catch(Exception e){status.setText("Export impossible : "+e.getMessage());} }
}
