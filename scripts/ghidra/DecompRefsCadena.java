// Ghidra headless: decompila las funciones que referencian cadenas que cumplen un regex
// Args: <salida.c> <regex1> [regex2 ...]  (se unen con |)
// @category SPSS
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.DataIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;

import java.io.PrintWriter;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.regex.Pattern;

public class DecompRefsCadena extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        Pattern p = Pattern.compile(String.join("|", java.util.Arrays.copyOfRange(a, 1, a.length)));
        Set<Function> funcs = new LinkedHashSet<>();
        StringBuilder cab = new StringBuilder();
        DataIterator it = currentProgram.getListing().getDefinedData(true);
        while (it.hasNext()) {
            Data d = it.next();
            if (!d.hasStringValue()) continue;
            String s = String.valueOf(d.getValue());
            if (!p.matcher(s).find()) continue;
            for (Reference r : getReferencesTo(d.getAddress())) {
                Function f = getFunctionContaining(r.getFromAddress());
                if (f != null) {
                    funcs.add(f);
                    cab.append("// \"").append(s).append("\" @ ").append(d.getAddress())
                       .append(" <- ").append(f.getName()).append(" @ ").append(f.getEntryPoint()).append("\n");
                }
            }
        }
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        try (PrintWriter w = new PrintWriter(a[0], "UTF-8")) {
            w.print(cab);
            for (Function f : funcs) {
                DecompileResults r = di.decompileFunction(f, 120, monitor);
                w.println("\n// ===== " + f.getName() + " @ " + f.getEntryPoint());
                w.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// fallo: " + r.getErrorMessage());
            }
        }
        println("funciones: " + funcs.size());
    }
}
