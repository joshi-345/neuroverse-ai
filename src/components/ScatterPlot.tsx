import React, { useRef, useEffect } from 'react';
import * as d3 from 'd3';

interface ScatterPlotProps {
  data: { id: string; name: string; age: number; mmse?: number }[];
  highlightIds: string[];
}

export function ScatterPlot({ data, highlightIds }: ScatterPlotProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || data.length === 0) return;

    // Filter out items without mmse
    const plotData = data.filter(d => typeof d.mmse === 'number');
    if (plotData.length === 0) return;

    const width = 800;
    const height = 200;
    const margin = { top: 20, right: 30, bottom: 30, left: 40 };

    // Clear previous
    d3.select(svgRef.current).selectAll("*").remove();

    const svg = d3.select(svgRef.current)
      .attr("viewBox", `0 0 ${width} ${height}`)
      .style("width", "100%")
      .style("height", "100%");

    const x = d3.scaleLinear()
      .domain([d3.min(plotData, d => d.age)! - 5, d3.max(plotData, d => d.age)! + 5])
      .range([margin.left, width - margin.right]);

    const y = d3.scaleLinear()
      .domain([0, 30]) // MMSE is 0-30
      .range([height - margin.bottom, margin.top]);

    // Add axes
    const xAxis = g => g
      .attr("transform", `translate(0,${height - margin.bottom})`)
      .call(d3.axisBottom(x).ticks(10).tickFormat(d3.format("d")))
      .call(g => g.select(".domain").attr("stroke", "#475569"))
      .call(g => g.selectAll(".tick line").attr("stroke", "#475569"))
      .call(g => g.selectAll(".tick text").attr("fill", "#94a3b8"));

    const yAxis = g => g
      .attr("transform", `translate(${margin.left},0)`)
      .call(d3.axisLeft(y).ticks(5))
      .call(g => g.select(".domain").attr("stroke", "#475569"))
      .call(g => g.selectAll(".tick line").attr("stroke", "#475569"))
      .call(g => g.selectAll(".tick text").attr("fill", "#94a3b8"));

    svg.append("g").call(xAxis);
    svg.append("g").call(yAxis);

    // Axis labels
    svg.append("text")
      .attr("x", width / 2)
      .attr("y", height - 5)
      .attr("text-anchor", "middle")
      .attr("fill", "#64748b")
      .attr("font-size", "10px")
      .attr("font-family", "monospace")
      .text("Age (Years)");

    svg.append("text")
      .attr("transform", "rotate(-90)")
      .attr("x", -height / 2)
      .attr("y", 12)
      .attr("text-anchor", "middle")
      .attr("fill", "#64748b")
      .attr("font-size", "10px")
      .attr("font-family", "monospace")
      .text("MMSE Score");

    // Grid lines
    const yGrid = g => g
      .attr("class", "grid-lines")
      .selectAll("line")
      .data(y.ticks(5))
      .join("line")
      .attr("x1", margin.left)
      .attr("x2", width - margin.right)
      .attr("y1", d => y(d))
      .attr("y2", d => y(d))
      .attr("stroke", "#334155")
      .attr("stroke-dasharray", "2,2");

    svg.append("g").call(yGrid);

    // Tooltip setup
    const tooltip = d3.select(svgRef.current.parentNode as HTMLElement)
      .append("div")
      .style("position", "absolute")
      .style("visibility", "hidden")
      .style("background-color", "rgba(15, 23, 42, 0.9)")
      .style("color", "#e2e8f0")
      .style("padding", "6px 10px")
      .style("border-radius", "4px")
      .style("border", "1px solid #334155")
      .style("font-size", "10px")
      .style("font-family", "monospace")
      .style("pointer-events", "none")
      .style("z-index", 10);

    // Add dots
    svg.append("g")
      .selectAll("circle")
      .data(plotData)
      .join("circle")
      .attr("cx", d => x(d.age))
      .attr("cy", d => y(d.mmse!))
      .attr("r", d => highlightIds.includes(d.id) ? 6 : 4)
      .attr("fill", d => highlightIds.includes(d.id) ? "#f59e0b" : "#3b82f6")
      .attr("opacity", d => highlightIds.includes(d.id) ? 1 : 0.6)
      .attr("stroke", d => highlightIds.includes(d.id) ? "#fff" : "none")
      .attr("stroke-width", 1.5)
      .on("mouseover", function(event, d) {
        d3.select(this)
          .attr("r", 7)
          .attr("opacity", 1);
        tooltip.style("visibility", "visible")
          .html(`<strong>${d.name}</strong><br/>Age: ${d.age}<br/>MMSE: ${d.mmse}`);
      })
      .on("mousemove", function(event) {
        // Find container position
        const container = (svgRef.current!.parentNode as HTMLElement).getBoundingClientRect();
        tooltip
          .style("top", (event.clientY - container.top - 40) + "px")
          .style("left", (event.clientX - container.left + 15) + "px");
      })
      .on("mouseout", function(event, d) {
        d3.select(this)
          .attr("r", highlightIds.includes(d.id) ? 6 : 4)
          .attr("opacity", highlightIds.includes(d.id) ? 1 : 0.6);
        tooltip.style("visibility", "hidden");
      });

    // Cleanup tooltip
    return () => {
      tooltip.remove();
    };

  }, [data, highlightIds]);

  return (
    <div className="relative w-full h-full flex flex-col">
      <div className="flex justify-between items-center mb-2 px-2">
        <h4 className="text-[10px] font-bold text-slate-400 uppercase tracking-widest font-mono">
          Population Trend: Age vs Cognitive Decline (MMSE)
        </h4>
        <div className="flex gap-4 text-[9px] font-mono">
          <div className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-blue-500 opacity-60"></span> All Sessions</div>
          <div className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-500 border border-white"></span> Compared Cases</div>
        </div>
      </div>
      <div className="flex-1 relative">
        <svg ref={svgRef}></svg>
      </div>
    </div>
  );
}
