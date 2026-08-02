use pyo3::prelude::*;
use std::collections::BinaryHeap;
use std::cmp::Ordering;

#[derive(Copy, Clone, Eq, PartialEq)]
struct State {
    cost: f64,
    node: usize,
}
impl Ord for State {
    fn cmp(&self, other: &Self) -> Ordering {
        other.cost.partial_cmp(&self.cost).unwrap_or(Ordering::Equal)
    }
}
impl PartialOrd for State {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

#[pyfunction]
fn fast_path(edges: Vec<(usize, usize, f64)>, source: usize, target: usize) -> PyResult<Vec<usize>> {
    let mut adj: Vec<Vec<(usize, f64)>> = vec![Vec::new(); edges.len() + 1];
    let max_node = edges.iter().flat_map(|(u,v,_)| vec![u,v]).max().unwrap_or(&0);
    adj.resize(max_node + 1, Vec::new());
    for (u, v, w) in edges {
        adj[u].push((v, w));
        adj[v].push((u, w));
    }
    let mut dist = vec![f64::INFINITY; adj.len()];
    let mut prev = vec![None; adj.len()];
    let mut heap = BinaryHeap::new();
    dist[source] = 0.0;
    heap.push(State { cost: 0.0, node: source });
    while let Some(State { cost, node }) = heap.pop() {
        if cost > dist[node] { continue; }
        if node == target { break; }
        for (next, w) in &adj[node] {
            let next_cost = cost + w;
            if next_cost < dist[*next] {
                dist[*next] = next_cost;
                prev[*next] = Some(node);
                heap.push(State { cost: next_cost, node: *next });
            }
        }
    }
    let mut path = Vec::new();
    let mut cur = target;
    while let Some(p) = prev[cur] {
        path.push(cur);
        cur = p;
    }
    path.push(source);
    path.reverse();
    Ok(path)
}

#[pymodule]
fn qiem_rs(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(fast_path, m)?)?;
    Ok(())
}