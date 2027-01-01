package room

import (
	"context"
	"testing"
	"time"
)

type result struct {
	epoch int
	score int
}

// A ready send can race with cancellation. The room also validates on receipt.
func offer(ctx context.Context, out chan<- result, item result) bool {
	if ctx.Err() != nil {
		return false
	}
	select {
	case out <- item:
		return true
	case <-ctx.Done():
		return false
	}
}

func accept(ctx context.Context, epoch int, item result) bool {
	return ctx.Err() == nil && item.epoch == epoch
}

// Signal when select evaluates Done, after the early cancellation check.
type observed struct {
	context.Context
	ready chan struct{}
}

func (c observed) Done() <-chan struct{} {
	close(c.ready)
	return c.Context.Done()
}

func TestFull(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	out := make(chan result, 1)
	out <- result{1, 8}
	done := make(chan bool, 1)
	started := make(chan struct{})
	go func() {
		done <- offer(observed{ctx, started}, out, result{1, 80})
	}()
	<-started
	cancel()
	select {
	case sent := <-done:
		if sent || len(out) != 1 || (<-out).score != 8 {
			t.Fatal("queue changed")
		}
	case <-time.After(2 * time.Second):
		t.Fatal("worker did not exit")
	}
}

func TestCurrent(t *testing.T) {
	ctx := context.Background()
	out := make(chan result, 1)
	if !offer(ctx, out, result{1, 8}) || !accept(ctx, 1, <-out) {
		t.Fatal("current result lost")
	}
}

func TestCancelled(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if offer(ctx, make(chan result, 1), result{1, 8}) || accept(ctx, 1, result{1, 8}) {
		t.Fatal("closed room")
	}
}

func TestReentry(t *testing.T) {
	if accept(context.Background(), 2, result{1, 8}) {
		t.Fatal("old result applied")
	}
}
